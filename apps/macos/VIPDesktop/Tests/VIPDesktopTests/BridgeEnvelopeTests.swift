import XCTest
@testable import VIPDesktop

private final class LockedExchangeToken: @unchecked Sendable {
    private let lock = NSLock()
    private var token: BridgeOperationOwnership.ExchangeToken?

    func set(_ token: BridgeOperationOwnership.ExchangeToken?) {
        lock.lock()
        self.token = token
        lock.unlock()
    }

    func get() -> BridgeOperationOwnership.ExchangeToken? {
        lock.lock()
        defer { lock.unlock() }
        return token
    }
}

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

    func testLaunchConfigurationBindsHybridAndVideoConfigsWithoutAmbientForwarding() {
        let parent = [
            "PATH": "/usr/bin",
            "VIP_FVS_HYBRID_CONFIG": "/ambient/hybrid.json",
            "VIP_FVS_VIDEO_CONFIG": "/ambient/video.json",
        ]
        let cfg = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            modelProfile: "",
            hybridConfigPath: "/trusted/hybrid.json",
            videoConfigPath: "/trusted/video.json",
            parentEnvironment: parent
        )
        XCTAssertTrue(cfg.arguments.contains("--hybrid-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/hybrid.json"))
        XCTAssertTrue(cfg.arguments.contains("--video-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/video.json"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_HYBRID_CONFIG"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_VIDEO_CONFIG"))
    }

    func testLaunchConfigurationUsesSharedLocalV2StartupContractOnlyWhenSelected() {
        let selected = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            localV2Selected: true,
            localV2ConfigPath: "/trusted/local-v2.json",
            expectedLocalV2ConfigSHA256: String(repeating: "a", count: 64)
        )
        let config = makeBridgeLaunchConfiguration(settings: selected, parentEnvironment: [:])
        XCTAssertTrue(config.arguments.contains("--local-v2-selected"))
        XCTAssertTrue(config.arguments.contains("--local-v2-config"))
        XCTAssertTrue(config.arguments.contains("/trusted/local-v2.json"))
        XCTAssertTrue(config.arguments.contains("--expected-local-v2-config-sha256"))
        XCTAssertTrue(config.arguments.contains(String(repeating: "a", count: 64)))

        let ordinary = makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/tmp/project",
                manifestPath: "/tmp/manifest.json", indexRoot: "/tmp/index"
            ), parentEnvironment: [:]
        )
        XCTAssertFalse(ordinary.arguments.contains("--local-v2-selected"))
    }

    func testHybridPointAndOrderedVideoResponsesDecodeAsDistinctRepresentations() throws {
        let hybridJSON = #"{"protocol_version":1,"request_id":"vip-h1","status":"OK","result":{"status":"HYBRID","lexical_state":"AVAILABLE","representation_kind":"POINT","terminology":{"lookup_key":"arabesque","canonical_terms":["arabesque"],"status":"CANONICAL"},"candidates":[{"rank":1,"score":0.032,"point_key":"pk-1","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["arabesque"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}]}}"#.data(using: .utf8)!
        let hybridEnv = try JSONDecoder().decode(BridgeEnvelope.self, from: hybridJSON)
        XCTAssertEqual(hybridEnv.result?.representation_kind, "POINT")
        XCTAssertEqual(hybridEnv.result?.lexical_state, "AVAILABLE")
        XCTAssertEqual(hybridEnv.result?.terminology?.status, "CANONICAL")
        let cand = try XCTUnwrap(hybridEnv.result?.candidates?.first)
        XCTAssertNil(cand.candidate_ref)
        XCTAssertEqual(cand.channelSummary, "Lexical only (FTS5)")
        XCTAssertEqual(cand.exact_term_matches, ["arabesque"])
        XCTAssertEqual(cand.binding_eligible, false)

        let videoJSON = #"{"protocol_version":1,"request_id":"vip-v1","status":"OK","result":{"status":"OK","representation_kind":"VIDEO_WINDOW","generation_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision_id":"11111111-1111-4111-8111-111111111111","hits":[{"rank":1,"score":0.95,"representation_kind":"VIDEO_WINDOW","generation_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision_id":"11111111-1111-4111-8111-111111111111","video_space_id":"vs-1","vector_row_id":0,"expected_ordinal":0,"window_fingerprint":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","source_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","stream_index":0,"start_pts":0,"end_pts_exclusive":3000,"timebase_num":1,"timebase_den":1000,"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!
        let videoEnv = try JSONDecoder().decode(BridgeEnvelope.self, from: videoJSON)
        XCTAssertEqual(videoEnv.result?.representation_kind, "VIDEO_WINDOW")
        let hit = try XCTUnwrap(videoEnv.result?.hits?.first)
        XCTAssertEqual(hit.start_pts, 0)
        XCTAssertEqual(hit.end_pts_exclusive, 3000)
        XCTAssertEqual(hit.timebase_num, 1)
        XCTAssertEqual(hit.timebase_den, 1000)
        XCTAssertFalse(hit.binding_eligible)
    }

    func testStartupSettingsCarryFullQualifiedTrustContextWithoutAmbientOverride() {
        let parent = [
            "PATH": "/usr/bin",
            "TMPDIR": "/tmp",
            "VIP_FVS_HYBRID_CONFIG": "/ambient/hybrid.json",
            "VIP_FVS_VIDEO_CONFIG": "/ambient/video.json",
            "VIP_FVS_SOURCE_MANIFEST": "/ambient/source.json",
            "VIP_FVS_EXPECTED_ATTESTATION_SHA256": "ambient-sha",
            "VIP_FVS_ALLOWED_INVENTORY_ROOT": "/ambient/inventory",
        ]
        let settings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            modelProfilePath: "/tmp/profile.json",
            sourceManifestPaths: ["/trusted/src1.json", "/trusted/src2.json"],
            expectedAttestationSHA256: "deadbeef1234",
            allowedInventoryRoot: "/trusted/inventory",
            attributeVerifiedOccurrences: true,
            hybridConfigPath: "/trusted/hybrid.json",
            videoConfigPath: "/trusted/video.json"
        )
        let cfg = makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: parent)
        XCTAssertTrue(cfg.arguments.contains("--source-manifest-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/src1.json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/src2.json"))
        XCTAssertTrue(cfg.arguments.contains("--expected-attestation-sha256"))
        XCTAssertTrue(cfg.arguments.contains("deadbeef1234"))
        XCTAssertTrue(cfg.arguments.contains("--allowed-inventory-root"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/inventory"))
        XCTAssertTrue(cfg.arguments.contains("--attribute-verified-occurrences"))
        XCTAssertTrue(cfg.arguments.contains("--hybrid-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/hybrid.json"))
        XCTAssertTrue(cfg.arguments.contains("--video-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/video.json"))
        XCTAssertFalse(cfg.arguments.contains("/ambient/source.json"))
        XCTAssertFalse(cfg.arguments.contains("ambient-sha"))
        XCTAssertFalse(cfg.arguments.contains("/ambient/inventory"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_SOURCE_MANIFEST"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_EXPECTED_ATTESTATION_SHA256"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_ALLOWED_INVENTORY_ROOT"))
    }

    func testAggregateResponseDecodesNestedPayloadAndPreservesIntegerPTS() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-17","status":"OK","result":{"status":"OK","operation":"personal-local-library-search","query_id":"query-17","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","hits":[{"rank":1,"score":0.9,"generation_id":"gen-1","revision_id":"rev-1","row_id":0,"expected_ordinal":0,"window_fingerprint":"window-1","occurrence_id":"occ-1","source_revision_id":"source-rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"start_pts":9007199254740993,"end_pts_exclusive":9007199254741993,"timebase_num":1001,"timebase_den":30000,"processor_receipt":{"processor_id":"fixture"},"policy":{"sampling_policy_id":"policy-1"},"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!

        let response = try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-17", submittedQuery: "plié"
        )

        XCTAssertEqual(response.status, "OK")
        XCTAssertEqual(response.hits.first?.start_pts, 9_007_199_254_740_993)
        XCTAssertEqual(response.hits.first?.end_pts_exclusive, 9_007_199_254_741_993)
        XCTAssertEqual(response.hits.first?.timebase_num, 1001)
        XCTAssertEqual(response.hits.first?.timebase_den, 30000)
    }

    func testAggregateResponseRejectsDuplicateKeysBeforeDecoding() {
        let data = #"{"protocol_version":1,"request_id":"vip-18","status":"OK","result":{"status":"OK","operation":"personal-local-library-search","operation":"search","query_id":"q","snapshot_sha256":"b","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        XCTAssertNoThrow(try JSONDecoder().decode(BridgeEnvelope.self, from: data))
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-18", submittedQuery: "plié"
        ))
    }

    func testAggregateResponseRejectsRequestIdentityAndNestedOperationMismatch() {
        let data = #"{"protocol_version":1,"request_id":"vip-other","status":"OK","result":{"status":"OK","operation":"search","query_id":"q","snapshot_sha256":"b","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-19", submittedQuery: "plié"
        ))
        let wrongOperation = #"{"protocol_version":1,"request_id":"vip-19","status":"OK","result":{"status":"OK","operation":"search","query_id":"q","snapshot_sha256":"b","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: wrongOperation, expectedRequestID: "vip-19", submittedQuery: "plié"
        ))
    }

    func testAggregateResponseRejectsZeroHitSuccessAndEmbeddedErrorCode() {
        let zeroHitSuccess = #"{"protocol_version":1,"request_id":"vip-24","status":"OK","result":{"status":"OK","operation":"personal-local-library-search","query_id":"q","snapshot_sha256":"b","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: zeroHitSuccess, expectedRequestID: "vip-24", submittedQuery: "q"
        ))
        let embeddedError = #"{"protocol_version":1,"request_id":"vip-24","status":"OK","result":{"status":"OK","operation":"personal-local-library-search","query_id":"q","snapshot_sha256":"b","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":"c","error_code":"SHOULD_NOT_BE_HERE","hits":[{"rank":1,"score":0.9,"generation_id":"g","revision_id":"r","row_id":0,"expected_ordinal":0,"window_fingerprint":"w","occurrence_id":"o","source_revision_id":"s","source_sha256":"a","stream_index":0,"start_pts":1,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":1,"processor_receipt":{},"policy":{},"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: embeddedError, expectedRequestID: "vip-24", submittedQuery: "q"
        ))
    }

    func testPlaybackTransportFailureDoesNotRequireNestedResult() {
        let transport = #"{"protocol_version":1,"request_id":"vip-25","status":"ERROR","error_code":"BRIDGE_REQUEST_INVALID"}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalPlaybackResponse(
            from: transport, expectedRequestID: "vip-25", occurrenceID: "o", sourceRevisionID: "s"
        )) { error in
            guard case BridgeError.transportFailure("BRIDGE_REQUEST_INVALID") = error else {
                return XCTFail("Expected transport failure, received \(error)")
            }
        }
    }

    func testAggregateJSONScannerRejectsExcessiveNesting() {
        let nested = String(repeating: "[", count: 65) + "0" + String(repeating: "]", count: 65)
        let data = "{\"protocol_version\":1,\"request_id\":\"vip-26\",\"status\":\"OK\",\"result\":\(nested)}".data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-26", submittedQuery: "q"
        ))
    }

    func testAggregateTransportAndNestedOperationFailuresStayDistinct() {
        let transport = #"{"protocol_version":1,"request_id":"vip-21","status":"ERROR","error_code":"BRIDGE_REQUEST_INVALID"}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: transport, expectedRequestID: "vip-21", submittedQuery: "q"
        )) { error in
            guard case BridgeError.transportFailure("BRIDGE_REQUEST_INVALID") = error else {
                return XCTFail("Expected transport failure, received \(error)")
            }
        }
        let operation = #"{"protocol_version":1,"request_id":"vip-22","status":"ERROR","result":{"status":"ERROR","error_code":"PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED","hits":[]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: operation, expectedRequestID: "vip-22", submittedQuery: "q"
        )) { error in
            guard case BridgeError.operationFailure("PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED") = error else {
                return XCTFail("Expected operation failure, received \(error)")
            }
        }
    }

    func testAggregateResponsePreservesThe65536ByteLimitWithoutTruncation() throws {
        let base = #"{"protocol_version":1,"request_id":"vip-23","status":"NO_MATCH","result":{"status":"NO_MATCH","operation":"personal-local-library-search","query_id":"q","snapshot_sha256":"b","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        let exactlyAtLimit = base + Data(repeating: 0x20, count: 65_536 - base.count)
        XCTAssertEqual(try decodePersonalLocalSearchResponse(
            from: exactlyAtLimit, expectedRequestID: "vip-23", submittedQuery: "q"
        ).status, "NO_MATCH")
        let overLimit = exactlyAtLimit + Data([0x20])
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: overLimit, expectedRequestID: "vip-23", submittedQuery: "q"
        )) { error in
            guard case BridgeError.responseTooLarge = error else {
                return XCTFail("Expected responseTooLarge, received \(error)")
            }
        }
    }

    func testAggregatePlaybackRequiresTheExactOccurrenceRevisionPair() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-20","status":"OK","result":{"status":"OK","availability":"AVAILABLE","occurrence_id":"occ-1","occurrence_identity_state":"VERIFIED","custody_state":"PRESERVED","source_revision_id":"source-rev-1","source_locator":"/tmp/source.mp4","playback_identity_continuity":"NOT_ESTABLISHED","error_code":null}}"#.data(using: .utf8)!
        let response = try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: "vip-20", occurrenceID: "occ-1", sourceRevisionID: "source-rev-1"
        )
        XCTAssertEqual(response.occurrence_id, "occ-1")
        XCTAssertEqual(response.source_revision_id, "source-rev-1")
        XCTAssertEqual(sourceIdentityPlaybackArguments(occurrenceID: "occ-1", sourceRevisionID: "source-rev-1"), [
            "occurrence_id": "occ-1", "source_revision_id": "source-rev-1",
        ])
        XCTAssertThrowsError(try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: "vip-20", occurrenceID: "occ-1", sourceRevisionID: "other-revision"
        ))
    }

    func testAggregateStartupArgumentsAreExplicitAndExcludeAmbientEnvironment() {
        let aggregate = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/authorization.json",
            authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model",
            modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64),
            processorDigest: "processor-sha256:fixture"
        )
        let launch = makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/project",
                manifestPath: "/manifest.json", indexRoot: "/index",
                personalLocalLibrarySearchConfiguration: aggregate
            ),
            parentEnvironment: ["PATH": "/usr/bin", "VIP_FVS_PERSONAL_LOCAL_LIBRARY_SEARCH_AUTHORIZATION_RECORD": "/ambient/record"]
        )

        XCTAssertTrue(launch.arguments.contains("--personal-local-library-search-authorization-record"))
        XCTAssertTrue(launch.arguments.contains("/trusted/authorization.json"))
        XCTAssertTrue(launch.arguments.contains("--expected-personal-local-library-search-authorization-sha256"))
        XCTAssertTrue(launch.arguments.contains(String(repeating: "a", count: 64)))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-model-root"))
        XCTAssertTrue(launch.arguments.contains("/trusted/model"))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-model-revision"))
        XCTAssertTrue(launch.arguments.contains("revision-7"))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-weights-sha256"))
        XCTAssertTrue(launch.arguments.contains(String(repeating: "b", count: 64)))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-processor-digest"))
        XCTAssertTrue(launch.arguments.contains("processor-sha256:fixture"))
        XCTAssertFalse(launch.arguments.contains("/ambient/record"))
        XCTAssertFalse(launch.environment.keys.contains("VIP_FVS_PERSONAL_LOCAL_LIBRARY_SEARCH_AUTHORIZATION_RECORD"))
    }

    func testAggregateStartupParserDistinguishesAbsentPartialAndMalformedBindings() {
        XCTAssertEqual(PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: []), .unconfigured)
        XCTAssertEqual(
            PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
                "--personal-local-library-search-authorization-record", "/trusted/record"
            ]),
            .invalid
        )
        XCTAssertEqual(
            PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
                "--personal-local-library-search-authorization-record", "/trusted/record",
                "--expected-personal-local-library-search-authorization-sha256", "not-a-sha256"
            ]),
            .invalid
        )
        let configured = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64), processorDigest: "processor-digest"
        )
        XCTAssertEqual(PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]), .configured(configured))

        let invalidLaunch = makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/project",
                manifestPath: "/manifest.json", indexRoot: "/index",
                personalLocalLibrarySearchConfiguration: nil
            ), parentEnvironment: [:]
        )
        XCTAssertFalse(invalidLaunch.arguments.contains("--personal-local-library-search-authorization-record"))
    }

    @MainActor
    func testAggregateCapabilitySeparatesConfigurationFromObservedBackendAcceptance() {
        let configuration = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64), processorDigest: "processor-digest"
        )
        let arguments = [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]
        let model = DiscoveryModel(launcherArguments: arguments)
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(configuration))
        XCTAssertEqual(model.startupSettings.personalLocalLibrarySearchConfiguration, configuration)
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(configuration),
                       "Configuration alone cannot be reported as operational acceptance.")
        model.projectRoot = "/changed/startup/context"
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(configuration),
                       "A startup-context change must clear any prior acceptance.")
    }

    func testOperationOwnershipSurvivesPresentationInvalidationAndIgnoresStaleCompletion() {
        let ownership = BridgeOperationOwnership()
        let transition = ownership.beginTransition(seconds: 0)
        XCTAssertNotNil(transition)
        XCTAssertTrue(ownership.finishTransition(transition!, configuration: nil, childRunning: true, success: true))
        let first = ownership.beginExchange()
        XCTAssertNotNil(first)
        ownership.invalidatePresentation()
        XCTAssertFalse(ownership.finishExchange(first))

        let second = ownership.beginExchange()
        XCTAssertNotNil(second)
        XCTAssertFalse(ownership.finishExchange(first))
        XCTAssertFalse(ownership.canBeginExchange)
        XCTAssertTrue(ownership.finishExchange(second))
        XCTAssertTrue(ownership.canBeginExchange)
    }

    func testOperationOwnershipTimeoutAndConfirmedChildExitKeepAdmissionClosed() {
        let timedOut = BridgeOperationOwnership()
        let initialTransition = timedOut.beginTransition(seconds: 0)
        XCTAssertNotNil(initialTransition)
        XCTAssertTrue(timedOut.finishTransition(initialTransition!, configuration: nil, childRunning: true, success: true))
        let active = timedOut.beginExchange()
        XCTAssertNotNil(active)
        XCTAssertNil(timedOut.beginTransition(seconds: 0))
        timedOut.markTransitionUnresolved(.drainTimedOut)
        XCTAssertFalse(timedOut.canBeginExchange)
        XCTAssertFalse(timedOut.finishExchange(active))
        XCTAssertFalse(timedOut.canBeginExchange)
        XCTAssertEqual(timedOut.shutdownDisposition, .drainTimedOut)

        let exited = BridgeOperationOwnership()
        let exitTransition = exited.beginTransition(seconds: 0)
        XCTAssertNotNil(exitTransition)
        XCTAssertTrue(exited.finishTransition(exitTransition!, configuration: nil, childRunning: false, success: true))
        XCTAssertFalse(exited.canBeginExchange)
        XCTAssertEqual(exited.shutdownDisposition, .stopped)
    }

    func testLifecycleTransitionExcludesCompetingExchangeUntilConfigurationIsBound() throws {
        let ownership = BridgeOperationOwnership()
        let transition = try XCTUnwrap(ownership.beginTransition(seconds: 0))
        let acquiredExchange = expectation(description: "exchange waits for transition")
        let releaseExchange = DispatchSemaphore(value: 0)
        let group = DispatchGroup()
        group.enter()
        let tokenBox = LockedExchangeToken()
        DispatchQueue.global().async {
            let token = ownership.beginExchange()
            tokenBox.set(token)
            acquiredExchange.fulfill()
            _ = releaseExchange.wait(timeout: .now() + 1)
            group.leave()
        }
        XCTAssertTrue(ownership.finishTransition(transition, configuration: nil, childRunning: true, success: true))
        wait(for: [acquiredExchange], timeout: 1)
        releaseExchange.signal()
        XCTAssertEqual(group.wait(timeout: .now() + 1), .success)
        let token = tokenBox.get()
        XCTAssertNotNil(token)
        XCTAssertTrue(ownership.finishExchange(token))
        XCTAssertTrue(ownership.canBeginExchange)
    }

    func testStaleExchangeCannotReopenAdmissionAndUnresolvedTransitionIsObservable() throws {
        let ownership = BridgeOperationOwnership()
        let transition = try XCTUnwrap(ownership.beginTransition(seconds: 0))
        XCTAssertTrue(ownership.finishTransition(transition, configuration: nil, childRunning: true, success: true))
        let exchange = try XCTUnwrap(ownership.beginExchange())
        ownership.invalidatePresentation()
        XCTAssertFalse(ownership.finishExchange(exchange))
        XCTAssertTrue(ownership.canBeginExchange)
        let unresolvedTransition = try XCTUnwrap(ownership.beginTransition(seconds: 0.001))
        ownership.markTransitionUnresolved()
        XCTAssertFalse(ownership.finishTransition(unresolvedTransition, configuration: nil, childRunning: true, success: true))
        XCTAssertFalse(ownership.canBeginExchange)
        XCTAssertEqual(ownership.shutdownDisposition, .unresolved)
    }

    func testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange() throws {
        let script = """
        import json, os, sys
        for line in sys.stdin:
            req = json.loads(line)
            sys.stdout.write(json.dumps({"protocol_version": 1, "request_id": req.get("request_id"), "status": "OK", "result": {"status": "OK", "pid": os.getpid()}}) + "\\n")
            sys.stdout.flush()
        """
        let bridge = PythonBridge()
        let base = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            hybridConfigPath: "/trusted/hybrid.json"
        )
        let cfg1 = BridgeLaunchConfiguration(executable: "/usr/bin/python3", arguments: ["-u", "-c", script], environment: ["PATH": "/usr/bin"])
        let cfg2 = BridgeLaunchConfiguration(executable: "/usr/bin/python3", arguments: ["-u", "-c", script, "--flag"], environment: ["PATH": "/usr/bin"])
        try bridge.start(configuration: cfg1)
        let firstData = try bridge.search(query: "q1", topK: 1)
        try bridge.start(configuration: cfg1)
        let secondData = try bridge.search(query: "q2", topK: 1)
        try bridge.start(configuration: cfg2)
        let thirdData = try bridge.search(query: "q3", topK: 1)

        struct PidPayload: Decodable { struct R: Decodable { let pid: Int }; let result: R }
        let pid1 = try JSONDecoder().decode(PidPayload.self, from: firstData).result.pid
        let pid2 = try JSONDecoder().decode(PidPayload.self, from: secondData).result.pid
        let pid3 = try JSONDecoder().decode(PidPayload.self, from: thirdData).result.pid
        XCTAssertEqual(pid1, pid2, "Unchanged configuration must retain running bridge process")
        XCTAssertNotEqual(pid1, pid3, "Changed configuration must restart bridge process")
        XCTAssertEqual(base.hybridConfigPath, "/trusted/hybrid.json")
    }

}
