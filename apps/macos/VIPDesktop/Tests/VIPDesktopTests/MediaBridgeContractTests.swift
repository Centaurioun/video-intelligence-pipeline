import XCTest
@testable import VIPDesktop

final class MediaBridgeContractTests: XCTestCase {
    func testLibraryPlaybackAcceptsLegacyAndExplicitTimingPayloads() throws {
        let legacy = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wireFrame([
            "status": "OK", "source_path": "/generated/clip.mp4", "relative_pts": 0,
            "timebase_num": 1, "timebase_den": 1000,
        ]))
        XCTAssertNoThrow(try BridgeResponseContract.validate(legacy, operation: .library_playback))

        let explicit = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wireFrame([
            "status": "OK", "source_path": "/generated/clip.mp4", "source_pts": 1024,
            "stream_start_pts": 1024, "relative_pts": 0, "timebase_num": 1, "timebase_den": 1000,
        ]))
        XCTAssertNoThrow(try BridgeResponseContract.validate(explicit, operation: .library_playback))

        let incomplete = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wireFrame([
            "status": "OK", "source_path": "/generated/clip.mp4", "source_pts": 1024,
            "relative_pts": 0, "timebase_num": 1, "timebase_den": 1000,
        ]))
        XCTAssertThrowsError(try BridgeResponseContract.validate(incomplete, operation: .library_playback))

        let mismatched = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wireFrame([
            "status": "OK", "source_path": "/generated/clip.mp4", "source_pts": 1025,
            "stream_start_pts": 1024, "relative_pts": 2, "timebase_num": 1, "timebase_den": 1000,
        ]))
        XCTAssertThrowsError(try BridgeResponseContract.validate(mismatched, operation: .library_playback))
    }

    func testMediaStatusUsesEmptyRequestAndExactClosedSuccessPayload() throws {
        let operation = try XCTUnwrap(BridgeOperation(rawValue: "media_status"))
        let request = try BridgeRequestContract.encode(requestID: "r", operation: "media_status", arguments: [:])
        let decodedRequest = try XCTUnwrap(JSONSerialization.jsonObject(with: request) as? [String: Any])
        XCTAssertEqual(decodedRequest["operation"] as? String, "media_status")
        XCTAssertEqual((decodedRequest["arguments"] as? [String: Any])?.count, 0)
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_status",
                                                               arguments: ["limit": 1]))

        let result: [String: Any] = [
            "status": "OK", "declared_count": 0, "presence_counts": [String: Int](),
            "index_counts": [String: Int](), "preview_counts": [String: Int](),
            "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": 0,
                      "archive_coverage_state": "NOT_OBSERVED"],
            "coverage_state": "UNKNOWN",
            "operation_eligibility": [
                "media_status": "AVAILABLE", "media_catalog": "AVAILABLE",
                "media_manifest": "CONDITIONAL", "media_image": "CONDITIONAL",
                "media_prepare": "UNAVAILABLE",
            ],
        ]
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self,
                                                 from: wireFrame(result))
        XCTAssertNoThrow(try BridgeResponseContract.validate(envelope, operation: operation))

        var malformed = result
        malformed["operation_eligibility"] = ["media_status": "AVAILABLE"]
        let malformedEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self,
                                                          from: wireFrame(malformed))
        XCTAssertThrowsError(try BridgeResponseContract.validate(malformedEnvelope, operation: operation))

        malformed = result
        malformed["pagination"] = ["next_offset": 0]
        let extraEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self,
                                                      from: wireFrame(malformed))
        XCTAssertThrowsError(try BridgeResponseContract.validate(extraEnvelope, operation: operation))
    }

    func testMediaStatusUnavailableAndExpiredAuthorityResponsesCarryNoSummary() throws {
        for (status, code) in [("UNAVAILABLE", "MEDIA_PRESENTATION_UNCONFIGURED"),
                               ("ERROR", "MEDIA_AUTHORITY_EXPIRED")] {
            let data = try wireFrame(["status": status, "error_code": code], envelopeStatus: status)
            let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
            XCTAssertNoThrow(try BridgeResponseContract.validate(envelope, operation: try XCTUnwrap(BridgeOperation(rawValue: "media_status"))))
        }

        let malformed = try JSONDecoder().decode(RawBridgeTransportEnvelope.self,
            from: wireFrame(["status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED",
                             "declared_count": 0], envelopeStatus: "UNAVAILABLE"))
        XCTAssertThrowsError(try BridgeResponseContract.validate(malformed, operation: try XCTUnwrap(BridgeOperation(rawValue: "media_status"))))
    }

    func testFrozenCatalogOperationNamesAndCompletePayload() throws {
        let filter: [String: Any] = ["index_state": "INDEXED"]
        XCTAssertNoThrow(try BridgeRequestContract.encode(requestID: "r", operation: "media_catalog",
            arguments: ["filter": filter, "limit": 1, "offset": 0]))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_catalog",
            arguments: ["filter": filter, "limit": 1, "offset": 0, "extra": true]))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_accept_catalog",
            arguments: ["scope": ["kind": "SOURCE"]]))

        let sourceKey: [String: Any] = [
            "catalog_sha256": String(repeating: "a", count: 64), "occurrence_id": "occ",
            "source_revision_id": "rev", "source_sha256": String(repeating: "b", count: 64), "stream_index": 0,
        ]
        let item: [String: Any] = [
            "source_key": sourceKey, "label": "sample.mp4", "presence_state": "PRESENT",
            "identity_state": "VERIFIED", "index_state": "INDEXED", "preview_state": "NOT_OBSERVED",
            "duration_seconds": NSNull(), "time_basis": NSNull(), "geometry": NSNull(),
        ]
        let raw = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","items":[\(try json(item))],"declared_count":1,"presence_counts":{"PRESENT":1},"index_counts":{"INDEXED":1},"preview_counts":{"NOT_OBSERVED":1},"scope":{"basis":"CURRENT_MANIFEST","declared_entry_count":1,"archive_coverage_state":"NOT_OBSERVED"},"coverage_state":"UNKNOWN","filtered_count":1,"limit":1,"offset":0,"next_offset":null}}
        """.utf8)
        let operation = try XCTUnwrap(BridgeOperation(rawValue: "media_catalog"))
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: raw)
        try BridgeResponseContract.validate(envelope, operation: operation)

        let missingIdentity = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","items":[{"source_key":{},"label":"x","presence_state":"UNKNOWN","identity_state":"UNKNOWN","index_state":"UNKNOWN","preview_state":"UNKNOWN","duration_seconds":null,"time_basis":null,"geometry":null}],"declared_count":1,"presence_counts":{},"index_counts":{},"preview_counts":{},"scope":{"basis":"CURRENT_MANIFEST","declared_entry_count":1,"archive_coverage_state":"NOT_OBSERVED"},"coverage_state":"UNKNOWN","filtered_count":1,"limit":1,"offset":0,"next_offset":null}}
        """.utf8)
        let invalid = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: missingIdentity)
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalid, operation: operation))
    }

    func testCatalogSourceGeometryIsNotBoundedByDerivativePixelCeiling() throws {
        let operation = try XCTUnwrap(BridgeOperation(rawValue: "media_catalog"))
        for geometry: [String: Any]? in [
            ["width": 1920, "height": 1080],
            ["width": 3840, "height": 2160],
            nil,
        ] {
            let envelope = try catalogEnvelope(geometry: geometry)
            XCTAssertNoThrow(try BridgeResponseContract.validate(envelope, operation: operation))
        }

        for geometry in [
            ["width": 0, "height": 1080],
            ["width": -1, "height": 1080],
            ["width": 1920, "height": 0],
            ["width": 1920, "height": -1],
            ["width": 1920.5, "height": 1080],
            ["width": "1920", "height": 1080],
        ] as [[String: Any]] {
            let envelope = try catalogEnvelope(geometry: geometry)
            XCTAssertThrowsError(try BridgeResponseContract.validate(envelope, operation: operation))
        }
    }

    func testDerivativeImageGeometryStillUsesPixelCeiling() throws {
        let scope: [String: Any] = ["kind": "SOURCE", "source": [
            "catalog_sha256": String(repeating: "a", count: 64), "occurrence_id": "occ",
            "source_revision_id": "rev", "source_sha256": String(repeating: "b", count: 64), "stream_index": 0,
        ]]
        let sample: [String: Any] = [
            "sample_id": "sample", "pts": 0, "timebase_num": 1, "timebase_den": 1000,
            "timing_basis": "SOURCE_NATIVE_PTS", "requested_position": NSNull(), "media_state": "READY",
            "derivative_id": "d", "profile": "CARD", "artifact_sha256": String(repeating: "b", count: 64),
            "mime": "image/jpeg", "byte_length": 1, "width": 1920, "height": 1080,
            "parent_commitment_sha256": String(repeating: "c", count: 64),
        ]
        let scopeJSON = String(data: try JSONSerialization.data(withJSONObject: scope, options: [.sortedKeys]), encoding: .utf8)!
        let sampleJSON = String(data: try JSONSerialization.data(withJSONObject: sample, options: [.sortedKeys]), encoding: .utf8)!
        let raw = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","scope":\(scopeJSON),"sample":\(sampleJSON),"manifest_commitment_sha256":"\(String(repeating: "c", count: 64))","image_bytes_base64":"AQ==","image_byte_length":1}}
        """.utf8)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: raw)
        XCTAssertThrowsError(try BridgeResponseContract.validate(envelope, operation: .media_image))
    }

    func testMediaOperationArgumentsAndPayload() throws {
        let scope: [String: Any] = ["kind": "SOURCE", "source": [
            "catalog_sha256": String(repeating: "a", count: 64), "occurrence_id": "occ",
            "source_revision_id": "rev", "source_sha256": String(repeating: "b", count: 64), "stream_index": 0,
        ]]
        let encoded = try BridgeRequestContract.encode(requestID: "r", operation: "media_image",
            arguments: ["scope": scope, "derivative_id": "d"])
        let request = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        XCTAssertEqual(request["operation"] as? String, "media_image")
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_image",
            arguments: ["scope": scope, "derivative_id": "d", "authority": "client"] as [String: Any]))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_manifest",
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
        try BridgeResponseContract.validate(envelope, operation: .media_image)

        let wrongScope = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","scope":[],"sample":{},"manifest_commitment_sha256":"x","image_bytes_base64":"AQ==","image_byte_length":1}}
        """.utf8)
        let invalid = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wrongScope)
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalid, operation: .media_image))
        let multipleImages = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","scope":\(scopeJSON),"sample":\(sampleJSON),"manifest_commitment_sha256":"x","image_bytes_base64":"AQ==","image_byte_length":1,"images":[]}}
        """.utf8)
        let invalidMultiple = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: multipleImages)
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalidMultiple, operation: .media_image))
    }

    func testRejectContradictorySuccessAndWrongScope() throws {
        let malformed = Data("""
        {"protocol_version":1,"request_id":"r","status":"ERROR","result":{"status":"OK","scope":{},"samples":[],"manifest_commitment_sha256":"x"}}
        """.utf8)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: malformed)
        XCTAssertThrowsError(try BridgeResponseContract.validate(envelope, operation: .media_manifest))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_accept_catalog",
            arguments: ["scope": ["kind": "WINDOW"], "extra": true]))
    }

    func testRequestedOffsetsTimingBasisAllowedOnlyForRetainedWindowWithRequestedPosition() throws {
        let retainedScope: [String: Any] = ["kind": "RETAINED_WINDOW", "selection_id": "personal:lib:gen:occ:fp"]
        let sourceScope: [String: Any] = ["kind": "SOURCE", "source": [
            "catalog_sha256": String(repeating: "a", count: 64), "occurrence_id": "occ",
            "source_revision_id": "rev", "source_sha256": String(repeating: "b", count: 64), "stream_index": 0,
        ]]
        let baseSample: [String: Any] = [
            "sample_id": "sample", "pts": 0, "timebase_num": 1, "timebase_den": 1000,
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "requested_position": ["requested_start_pts": 0, "requested_seek_seconds": 0],
            "media_state": "READY", "derivative_id": "d", "profile": "CARD",
            "artifact_sha256": String(repeating: "b", count: 64), "mime": "image/jpeg",
            "byte_length": 1, "width": 1, "height": 1,
            "parent_commitment_sha256": String(repeating: "c", count: 64),
        ]

        func manifestEnvelope(scope: [String: Any], sample: [String: Any]) throws -> RawBridgeTransportEnvelope {
            let result: [String: Any] = [
                "status": "OK", "scope": scope, "samples": [sample],
                "manifest_commitment_sha256": String(repeating: "c", count: 64),
                "physical_sample_count": 1, "rendition_count": 1, "limit": 8, "offset": 0, "next_offset": NSNull(),
            ]
            return try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wireFrame(result))
        }

        // RETAINED_WINDOW accepts REQUESTED_OFFSETS_NOT_NATIVE_PTS when requested_position is present.
        XCTAssertNoThrow(try BridgeResponseContract.validate(
            try manifestEnvelope(scope: retainedScope, sample: baseSample), operation: .media_manifest
        ))

        // RETAINED_WINDOW rejects REQUESTED_OFFSETS_NOT_NATIVE_PTS when requested_position is null or > 1024 bytes.
        var missingPos = baseSample
        missingPos["requested_position"] = NSNull()
        XCTAssertThrowsError(try BridgeResponseContract.validate(
            try manifestEnvelope(scope: retainedScope, sample: missingPos), operation: .media_manifest
        ))
        var hugePos = baseSample
        hugePos["requested_position"] = ["pad": String(repeating: "x", count: 1100)]
        XCTAssertThrowsError(try BridgeResponseContract.validate(
            try manifestEnvelope(scope: retainedScope, sample: hugePos), operation: .media_manifest
        ))

        // SOURCE scope rejects REQUESTED_OFFSETS_NOT_NATIVE_PTS even when requested_position is present.
        XCTAssertThrowsError(try BridgeResponseContract.validate(
            try manifestEnvelope(scope: sourceScope, sample: baseSample), operation: .media_manifest
        ))
    }

    func testLibraryCatalogOptionalOccurrenceIDContract() throws {
        XCTAssertEqual(BridgeOperation.library_catalog.requiredArguments, ["library_id"])
        XCTAssertEqual(BridgeOperation.library_catalog.allowedArguments, ["library_id", "limit", "offset", "occurrence_id"])

        let unfiltered = try BridgeRequestContract.encode(
            requestID: "req-unfiltered", operation: "library_catalog",
            arguments: ["library_id": "lib-1", "limit": 50, "offset": 0]
        )
        XCTAssertFalse(unfiltered.isEmpty)

        let targeted = try BridgeRequestContract.encode(
            requestID: "req-targeted", operation: "library_catalog",
            arguments: ["library_id": "lib-1", "occurrence_id": "occ-1500", "limit": 1, "offset": 0]
        )
        let decoded = try XCTUnwrap(JSONSerialization.jsonObject(with: targeted) as? [String: Any])
        let arguments = try XCTUnwrap(decoded["arguments"] as? [String: Any])
        XCTAssertEqual(arguments["occurrence_id"] as? String, "occ-1500")
        XCTAssertEqual(arguments["limit"] as? Int, 1)
        XCTAssertEqual(arguments["offset"] as? Int, 0)

        for invalidArguments in [
            ["library_id": "lib-1", "occurrence_id": ""],
            ["library_id": "lib-1", "occurrence_id": "   "],
            ["library_id": "lib-1", "occurrence_id": 42],
            ["library_id": "lib-1", "occurrence_id": "occ-1500", "limit": 101],
            ["library_id": "lib-1", "occurrence_id": "occ-1500", "offset": -1],
        ] as [[String: Any]] {
            XCTAssertThrowsError(try BridgeRequestContract.encode(
                requestID: "req-invalid", operation: "library_catalog", arguments: invalidArguments
            ))
        }
    }

    private func json(_ value: Any) throws -> String {
        let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
        return String(data: data, encoding: .utf8)!
    }

    private func wireFrame(_ result: [String: Any], envelopeStatus: String = "OK") throws -> Data {
        try JSONSerialization.data(withJSONObject: [
            "protocol_version": 1, "request_id": "r", "status": envelopeStatus, "result": result,
        ], options: [.sortedKeys])
    }

    private func catalogEnvelope(geometry: [String: Any]?) throws -> RawBridgeTransportEnvelope {
        let sourceKey: [String: Any] = [
            "catalog_sha256": String(repeating: "a", count: 64), "occurrence_id": "occ",
            "source_revision_id": "rev", "source_sha256": String(repeating: "b", count: 64), "stream_index": 0,
        ]
        let item: [String: Any] = [
            "source_key": sourceKey, "label": "sample.mp4", "presence_state": "PRESENT",
            "identity_state": "VERIFIED", "index_state": "INDEXED", "preview_state": "NOT_OBSERVED",
            "duration_seconds": NSNull(), "time_basis": NSNull(), "geometry": geometry ?? NSNull(),
        ]
        let raw = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","items":[\(try json(item))],"declared_count":1,"presence_counts":{"PRESENT":1},"index_counts":{"INDEXED":1},"preview_counts":{"NOT_OBSERVED":1},"scope":{"basis":"CURRENT_MANIFEST","declared_entry_count":1,"archive_coverage_state":"NOT_OBSERVED"},"coverage_state":"UNKNOWN","filtered_count":1,"limit":1,"offset":0,"next_offset":null}}
        """.utf8)
        return try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: raw)
    }
}
