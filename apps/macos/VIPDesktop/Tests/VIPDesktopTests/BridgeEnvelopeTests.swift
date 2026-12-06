import XCTest
@testable import VIPDesktop

final class BridgeEnvelopeTests: XCTestCase {
    func testLaunchConfigurationBindsStoreRecoveryAndExcludesAmbientAuthority() {
        let parent = [
            "PATH": "/usr/bin", "TMPDIR": "/tmp", "HOME": "/private/home",
            "VIP_FVS_TRUST_CONFIG": "/private/trust.json",
            "VIP_FVS_ACTIVATION_SLOT": "archive",
            "VIP_FVS_SYNTHETIC_RECOVERY_CONFIG": "/tmp/recovery.json",
        ]
        let first = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3", projectRoot: "/tmp/project", manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/index", modelProfile: "", parentEnvironment: parent
        )
        let changedStoreRoot = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3", projectRoot: "/tmp/project", manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/other-index", modelProfile: "", parentEnvironment: parent
        )

        XCTAssertTrue(first.arguments.contains("/tmp/index/collections.sqlite3"))
        XCTAssertFalse(first.arguments.contains("--synthetic-recovery-config"))
        XCTAssertFalse(first.arguments.contains("/tmp/recovery.json"))
        XCTAssertFalse(first.environment.keys.contains("HOME"))
        XCTAssertFalse(first.environment.keys.contains("VIP_FVS_TRUST_CONFIG"))
        XCTAssertFalse(first.environment.keys.contains("VIP_FVS_ACTIVATION_SLOT"))
        XCTAssertFalse(first.environment.keys.contains("VIP_FVS_SYNTHETIC_RECOVERY_CONFIG"))
        XCTAssertNotEqual(first, changedStoreRoot)
    }

    func testSearchResponseDecodesPathFreeCandidateAndNativeTiming() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-1","status":"OK","result":{"status":"OK","index_availability":"AVAILABLE","candidates":[{"candidate_ref":"opaque-ref","source_revision_ref":"opaque-revision","source_occurrence_ref":null,"query":"plié","rank":1,"score":0.8,"candidate_type":"POINT","evidence_class":"MATCHED","source_sample_pts":9001,"source_timebase_num":1001,"source_timebase_den":30000,"selected_stream_index":0,"stream_attribution_state":"VERIFIED","occurrence_identity_state":"VERIFIED","source_availability":"AVAILABLE","preview_availability":"NOT_OBSERVED","interval_availability":"UNAVAILABLE","interval_start_pts":null,"interval_end_pts_exclusive":null,"interval_timebase_num":null,"interval_timebase_den":null,"interval_provenance":null}]}}"#.data(using: .utf8)!
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        let candidate = try XCTUnwrap(response.result?.candidates?.first)
        XCTAssertEqual(candidate.candidate_ref, "opaque-ref")
        XCTAssertEqual(candidate.source_sample_pts, 9001)
        XCTAssertEqual(candidate.source_timebase_num, 1001)
        XCTAssertNil(candidate.interval_start_pts)
    }
    func testPreviewResponseDecodesOnlyItsLocalLocator() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-2","status":"OK","result":{"status":"OK","availability":"AVAILABLE","source_verification_state":"VERIFIED_AT_ADMISSION","playback_identity_continuity":"NOT_ESTABLISHED","error_code":null,"source_locator":"/tmp/synthetic.mp4"}}"#.data(using: .utf8)!
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        XCTAssertEqual(response.result?.availability, "AVAILABLE")
        XCTAssertEqual(response.result?.source_locator, "/tmp/synthetic.mp4")
    }

    func testCachedPreviewDecodesBoundedMetadataAndImagePayload() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-3","status":"OK","result":{"status":"OK","availability":"AVAILABLE","preview_kind":"FILMSTRIP","stream_index":0,"layout":"6x1","frame_count":6,"requested_sample_offsets_seconds":[0,1,2,3,4,5],"timing_basis":"REQUESTED_OFFSETS_NOT_NATIVE_PTS","preview_bytes_base64":"/9j/2Q==","error_code":null}}"#.data(using: .utf8)!
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        XCTAssertEqual(response.result?.preview_kind, "FILMSTRIP")
        XCTAssertEqual(response.result?.timing_basis, "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        XCTAssertEqual(response.result?.requested_sample_offsets_seconds, [0, 1, 2, 3, 4, 5])
        XCTAssertEqual(Data(base64Encoded: try XCTUnwrap(response.result?.preview_bytes_base64)), Data([0xff, 0xd8, 0xff, 0xd9]))
        XCTAssertNil(response.result?.source_locator)
    }

    func testLibraryAndCollectionResponsesKeepAvailabilitySeparateFromSavedIdentity() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-4","status":"OK","result":{"status":"OK","total":1,"offset":0,"sources":[{"occurrence_id":"occ-1","occurrence_identity_state":"VERIFIED","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"UNAVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"AVAILABLE","playback_state":"UNAVAILABLE"}],"collection":{"collection_id":"e5f43c47-4aaf-4be0-a0ba-175123f7c18d","title":"Saved","created_at":"2026-12-02T00:00:00Z","updated_at":"2026-12-02T00:00:00Z"},"selections":[{"selection_id":"543a983f-fafc-4724-a93a-f33131aebd75","collection_id":"e5f43c47-4aaf-4be0-a0ba-175123f7c18d","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"pts":9001,"timebase_num":1001,"timebase_den":30000,"generation_id":"gen-1","semantic_space_id":"space-1","source_availability":"UNAVAILABLE","current_identity_state":"MATCHED","index_evidence_state":"INDEXED"}]}}"#.data(using: .utf8)!
        let result = try XCTUnwrap(JSONDecoder().decode(BridgeEnvelope.self, from: data).result)
        let source = try XCTUnwrap(result.sources?.first)
        let selection = try XCTUnwrap(result.selections?.first)
        XCTAssertEqual(source.index_evidence_state, "INDEXED")
        XCTAssertEqual(source.source_availability, "UNAVAILABLE")
        XCTAssertEqual(selection.current_identity_state, "MATCHED")
        XCTAssertEqual(selection.pts, 9001)
        XCTAssertEqual(selection.timebase_num, 1001)
    }

}
