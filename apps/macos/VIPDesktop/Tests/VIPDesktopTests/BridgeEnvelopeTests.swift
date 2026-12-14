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

    func testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange() throws {
        // Model-free deterministic version preserving the exact retention/replacement contract
        // without launching unmanaged physical Python processes during ordinary unit runs.
        final class FakeSession: BridgeChildSession, @unchecked Sendable {
            let generationID: BridgeGenerationID
            let configuration: BridgeLaunchConfiguration
            let fakePid: Int32
            private let lock = NSLock()
            private var running = true
            private var nextResponse: Data = Data()

            init(generationID: BridgeGenerationID, configuration: BridgeLaunchConfiguration, pid: Int32) {
                self.generationID = generationID
                self.configuration = configuration
                self.fakePid = pid
            }

            var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
            var processIdentifier: Int32? { fakePid }

            func writeAll(_ data: Data) throws {
                let obj = try JSONSerialization.jsonObject(with: data) as! [String: Any]
                let reqID = obj["request_id"] as! String
                let resp: [String: Any] = [
                    "protocol_version": 1,
                    "request_id": reqID,
                    "status": "OK",
                    "result": ["status": "OK", "candidates": [], "pid": Int(fakePid)],
                ]
                var encoded = try JSONSerialization.data(withJSONObject: resp)
                encoded.append(0x0a)
                lock.lock()
                nextResponse = encoded
                lock.unlock()
            }

            func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk {
                lock.lock()
                let data = nextResponse
                nextResponse = Data()
                lock.unlock()
                return data.isEmpty ? .eof : .data(data)
            }

            func interruptIO() {}

            func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome {
                lock.lock()
                running = false
                lock.unlock()
                return .retired(exitStatus: 0, reason: 1)
            }

            func closeHandlesAfterUnwind() {}
        }

        final class FakeFactory: BridgeSessionFactory, @unchecked Sendable {
            private let lock = NSLock()
            private var nextPid: Int32 = 40_000
            func launch(
                generationID: BridgeGenerationID,
                configuration: BridgeLaunchConfiguration,
                onExit: @escaping BridgeExitObserver
            ) throws -> any BridgeChildSession {
                lock.lock()
                nextPid += 1
                let pid = nextPid
                lock.unlock()
                return FakeSession(generationID: generationID, configuration: configuration, pid: pid)
            }
        }

        let bridge = PythonBridge(sessionFactory: FakeFactory())
        defer { bridge.stop() }
        let base = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            hybridConfigPath: "/trusted/hybrid.json"
        )
        let cfg1 = BridgeLaunchConfiguration(executable: "/usr/bin/python3", arguments: ["-u", "-c", "noop"], environment: ["PATH": "/usr/bin"])
        let cfg2 = BridgeLaunchConfiguration(executable: "/usr/bin/python3", arguments: ["-u", "-c", "noop", "--flag"], environment: ["PATH": "/usr/bin"])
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

    func testPersonalLocalLibraryStartupConfigRequiresAllSixFieldsAndFailsClosed() throws {
        let validHex = String(repeating: "a", count: 64)
        let validSettings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            personalLocalLibraryAuthorizationRecordPath: "/trusted/auth.json",
            expectedPersonalLocalLibraryAuthorizationSHA256: validHex,
            personalLocalLibraryModelRoot: "/trusted/models/eg2",
            personalLocalLibraryModelRevision: "rev-2026-12",
            personalLocalLibraryWeightsSHA256: String(repeating: "b", count: 64),
            personalLocalLibraryProcessorDigest: String(repeating: "c", count: 64)
        )
        let cfg = try makeValidatedBridgeLaunchConfiguration(settings: validSettings, parentEnvironment: [:])
        XCTAssertTrue(cfg.arguments.contains("--personal-local-library-search-authorization-record"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/auth.json"))
        XCTAssertTrue(cfg.arguments.contains("--expected-personal-local-library-search-authorization-sha256"))
        XCTAssertTrue(cfg.arguments.contains(validHex))
        XCTAssertTrue(cfg.arguments.contains("--personal-local-library-model-root"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/models/eg2"))
        XCTAssertTrue(cfg.arguments.contains("--personal-local-library-model-revision"))
        XCTAssertTrue(cfg.arguments.contains("rev-2026-12"))
        XCTAssertTrue(cfg.arguments.contains("--personal-local-library-weights-sha256"))
        XCTAssertTrue(cfg.arguments.contains("--personal-local-library-processor-digest"))

        // Partial config must fail closed
        var partial = validSettings
        partial.personalLocalLibraryProcessorDigest = ""
        XCTAssertThrowsError(try makeValidatedBridgeLaunchConfiguration(settings: partial, parentEnvironment: [:])) { error in
            guard case BridgeError.invalidStartupConfiguration = error else {
                return XCTFail("Expected invalidStartupConfiguration, got \(error)")
            }
        }

        // Relative or traversal path must fail closed
        var traversal = validSettings
        traversal.personalLocalLibraryModelRoot = "/trusted/../escape"
        XCTAssertThrowsError(try makeValidatedBridgeLaunchConfiguration(settings: traversal, parentEnvironment: [:]))

        // Non-hex SHA256 must fail closed
        var badDigest = validSettings
        badDigest.personalLocalLibraryWeightsSHA256 = "not-a-sha256"
        XCTAssertThrowsError(try makeValidatedBridgeLaunchConfiguration(settings: badDigest, parentEnvironment: [:]))
    }

    func testSharedWireContractFixturesMatchSwiftCodecAnd24Operations() throws {
        let testFileURL = URL(fileURLWithPath: #filePath)
        let repoRoot = testFileURL
            .deletingLastPathComponent() // VIPDesktopTests
            .deletingLastPathComponent() // Tests
            .deletingLastPathComponent() // VIPDesktop
            .deletingLastPathComponent() // macos
            .deletingLastPathComponent() // apps
            .deletingLastPathComponent() // repo root
        let fixtureURL = repoRoot.appendingPathComponent("tests/contracts/bridge_wire/wire_contract_fixtures.json")
        let fixtureData = try Data(contentsOf: fixtureURL)
        let root = try XCTUnwrap(try JSONSerialization.jsonObject(with: fixtureData) as? [String: Any])

        let operations = try XCTUnwrap(root["operations"] as? [String])
        XCTAssertEqual(operations.count, 24)
        XCTAssertEqual(Set(operations), Set(BridgeOperation.allCases.map(\.rawValue)))

        let validCases = try XCTUnwrap(root["valid_envelopes"] as? [[String: Any]])
        for entry in validCases {
            let opName = try XCTUnwrap(entry["operation"] as? String)
            let op = try XCTUnwrap(BridgeOperation(rawValue: opName))
            let reqID = try XCTUnwrap(entry["request_id"] as? String)
            let rawJSON = try XCTUnwrap(entry["raw_json"] as? String)
            let rawData = Data(rawJSON.utf8)

            let envelope = try BridgeWireCodec.validateCommonEnvelope(rawLineBytes: rawData, expectedRequestID: reqID)
            let request: TypedBridgeRequest
            if op == .sourceIdentityPlayback {
                let occ = try XCTUnwrap(entry["occurrence_id"] as? String)
                if (entry["playback_variant"] as? String) == "aggregate" {
                    let rev = try XCTUnwrap(entry["source_revision_id"] as? String)
                    request = TypedBridgeRequest(
                        operation: op,
                        arguments: ["occurrence_id": .string(occ), "source_revision_id": .string(rev)],
                        playbackVariant: .aggregateExactPair(occurrenceID: occ, sourceRevisionID: rev)
                    )
                } else {
                    request = TypedBridgeRequest(
                        operation: op,
                        arguments: ["occurrence_id": .string(occ)],
                        playbackVariant: .legacyOccurrenceOnly(occurrenceID: occ)
                    )
                }
            } else if op == .searchPersonalLocalLibrary, let query = entry["query"] as? String {
                request = TypedBridgeRequest(operation: op, arguments: ["query": .string(query), "top_k": .int(10)])
            } else {
                request = TypedBridgeRequest(operation: op, arguments: ["query": .string("test")])
            }
            try BridgeWireCodec.validateOperationPayload(envelope: envelope, request: request)

            if (entry["name"] as? String) == "personal_local_library_exact_signed_pts" {
                let decoded = try BridgeWireCodec.decodePersonalLocalSearchResponse(from: try XCTUnwrap(envelope.rawResultBytes))
                let hit = try XCTUnwrap(decoded.hits.first)
                XCTAssertEqual(hit.start_pts, -1200)
                XCTAssertEqual(hit.end_pts_exclusive, 9_007_199_254_740_993)
                XCTAssertEqual(hit.timebase_num, 1001)
                XCTAssertEqual(hit.timebase_den, 30000)
            }
        }

        let invalidCases = try XCTUnwrap(root["invalid_envelopes"] as? [[String: Any]])
        for entry in invalidCases {
            let reqID = try XCTUnwrap(entry["request_id"] as? String)
            let rawJSON = try XCTUnwrap(entry["raw_json"] as? String)
            let expectedReason = try XCTUnwrap(entry["expected_reason"] as? String)
            XCTAssertThrowsError(
                try BridgeWireCodec.validateCommonEnvelope(rawLineBytes: Data(rawJSON.utf8), expectedRequestID: reqID),
                "Fixture \(entry["name"] ?? "") should have been rejected"
            ) { error in
                guard case BridgeError.protocolViolation(let violation) = error else {
                    return XCTFail("Expected protocolViolation for \(expectedReason), got \(error)")
                }
                switch expectedReason {
                case "duplicate_key":
                    if case .duplicateJSONKey = violation { break }
                    XCTFail("Expected duplicateJSONKey, got \(violation)")
                case "contradictory_envelope":
                    if case .contradictoryEnvelope = violation { break }
                    XCTFail("Expected contradictoryEnvelope, got \(violation)")
                case "request_id_mismatch":
                    if case .requestIDMismatch = violation { break }
                    XCTFail("Expected requestIDMismatch, got \(violation)")
                case "missing_result":
                    if case .missingResultObject = violation { break }
                    XCTFail("Expected missingResultObject, got \(violation)")
                case "protocol_version":
                    if case .unsupportedProtocolVersion = violation { break }
                    XCTFail("Expected unsupportedProtocolVersion, got \(violation)")
                default:
                    XCTFail("Unhandled expected_reason \(expectedReason)")
                }
            }
        }
    }

    func testWireFramerHandlesFragmentationBoundariesBlankAndTrailingBytes() throws {
        final class ChunkedSession: BridgeChildSession, @unchecked Sendable {
            let generationID = BridgeGenerationID(sequence: 1)
            let configuration = BridgeLaunchConfiguration(executable: "/bin/true", arguments: [], environment: [:])
            var isRunning: Bool { true }
            var processIdentifier: Int32? { 1234 }
            private var chunks: [BridgeReadChunk]

            init(chunks: [BridgeReadChunk]) { self.chunks = chunks }
            func writeAll(_ data: Data) throws {}
            func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk {
                guard !chunks.isEmpty else { return .eof }
                return chunks.removeFirst()
            }
            func interruptIO() {}
            func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome { .retired(exitStatus: 0, reason: 1) }
            func closeHandlesAfterUnwind() {}
        }

        // Fragmented valid record across 3 chunks
        let frag = ChunkedSession(chunks: [
            .data(Data(#"{"protocol_version":1,"#.utf8)),
            .data(Data(#""request_id":"r1","status":"OK""#.utf8)),
            .data(Data(#","result":{"status":"OK"}}"#.utf8) + Data([0x0a])),
        ])
        let framed = try BridgeLineFramer.readSingleResponseLine(from: frag)
        XCTAssertEqual(String(decoding: framed, as: UTF8.self), #"{"protocol_version":1,"request_id":"r1","status":"OK","result":{"status":"OK"}}"#)

        // Blank record rejected
        let blank = ChunkedSession(chunks: [.data(Data([0x0a]))])
        XCTAssertThrowsError(try BridgeLineFramer.readSingleResponseLine(from: blank)) { err in
            XCTAssertEqual(err as? BridgeError, .protocolViolation(.blankRecord))
        }

        // Missing LF at EOF rejected
        let noLF = ChunkedSession(chunks: [.data(Data(#"{"status":"OK"}"#.utf8)), .eof])
        XCTAssertThrowsError(try BridgeLineFramer.readSingleResponseLine(from: noLF)) { err in
            XCTAssertEqual(err as? BridgeError, .protocolViolation(.missingNewline))
        }

        // Unexpected trailing bytes after LF rejected
        let trailing = ChunkedSession(chunks: [.data(Data("{\"a\":1}\n{\"b\":2}\n".utf8))])
        XCTAssertThrowsError(try BridgeLineFramer.readSingleResponseLine(from: trailing)) { err in
            XCTAssertEqual(err as? BridgeError, .protocolViolation(.unsolicitedTrailingBytes(count: 8)))
        }

        // Exact 65,536-byte LF-inclusive boundary accepted
        let exactBody = Data(repeating: 0x61, count: maximumBridgeLineBytes - 1)
        let exactSession = ChunkedSession(chunks: [.data(exactBody + Data([0x0a]))])
        let exactFramed = try BridgeLineFramer.readSingleResponseLine(from: exactSession)
        XCTAssertEqual(exactFramed.count, maximumBridgeLineBytes - 1)

        // 65,537-byte LF-inclusive rejected as responseTooLarge
        let overBody = Data(repeating: 0x61, count: maximumBridgeLineBytes)
        let overSession = ChunkedSession(chunks: [.data(overBody + Data([0x0a]))])
        XCTAssertThrowsError(try BridgeLineFramer.readSingleResponseLine(from: overSession)) { err in
            XCTAssertEqual(err as? BridgeError, .responseTooLarge)
        }
    }

    func testRequestEncodingRejectsOversizedRequestsBeforeWrite() {
        let hugeQuery = String(repeating: "x", count: maximumBridgeLineBytes)
        let req = TypedBridgeRequest(operation: .search, arguments: ["query": .string(hugeQuery)])
        XCTAssertThrowsError(try BridgeWireCodec.encodeRequestFrame(requestID: "vip-1-abc", request: req)) { err in
            XCTAssertEqual(err as? BridgeError, .requestTooLarge)
        }
    }

    func testValidateExactPTSRejectsFloatingPointAndPreservesUnmutatedResultSlice() throws {
        // Floating-point PTS (12.5) must be rejected on search_video
        let floatPTS = #"{"protocol_version":1,"request_id":"vip-fp-1","status":"OK","result":{"status":"OK","hits":[{"start_pts":12.5,"end_pts_exclusive":100,"timebase_num":1,"timebase_den":1000}]}}"#
        let fpEnv = try BridgeWireCodec.validateCommonEnvelope(
            rawLineBytes: Data(floatPTS.utf8),
            expectedRequestID: "vip-fp-1"
        )
        let req = TypedBridgeRequest(operation: .searchVideo, arguments: ["query": .string("jump")])
        XCTAssertThrowsError(try BridgeWireCodec.validateOperationPayload(envelope: fpEnv, request: req)) { err in
            guard case BridgeError.protocolViolation(.invalidOperationPayload) = err else {
                return XCTFail("Expected invalidOperationPayload for float PTS, got \(err)")
            }
        }

        // Exact Int64 > 2^53 in rawResultBytes must match exact original substring without re-serialization
        let query = "ballet leap"
        let querySHA = BridgeWireCodec.sha256Hex(query)
        let rawResult = #"{"status":"OK","operation":"personal-local-library-search","query_id":"q-exact","snapshot_sha256":"\#(String(repeating: "1", count: 64))","query_sha256":"\#(querySHA)","compatibility_sha256":"\#(String(repeating: "2", count: 64))","hits":[{"rank":1,"score":0.9,"generation_id":"g1","revision_id":"r1","row_id":1,"expected_ordinal":0,"window_fingerprint":"fp1","occurrence_id":"occ1","source_revision_id":"srev1","source_sha256":"\#(String(repeating: "3", count: 64))","stream_index":0,"start_pts":-42,"end_pts_exclusive":9007199254740993,"timebase_num":1001,"timebase_den":30000,"processor_receipt":{},"policy":{},"evidence_class":"MATCHED","binding_eligible":true}]}"#
        let envelopeLine = #"{"protocol_version":1,"request_id":"vip-exact-1","status":"OK","result":\#(rawResult)}"#
        let exactEnv = try BridgeWireCodec.validateCommonEnvelope(
            rawLineBytes: Data(envelopeLine.utf8),
            expectedRequestID: "vip-exact-1"
        )
        XCTAssertEqual(exactEnv.rawResultBytes, Data(rawResult.utf8), "rawResultBytes must preserve exact unmutated bytes")
        let decoded = try BridgeWireCodec.decodePersonalLocalSearchResponse(from: try XCTUnwrap(exactEnv.rawResultBytes))
        XCTAssertEqual(decoded.hits.first?.start_pts, -42)
        XCTAssertEqual(decoded.hits.first?.end_pts_exclusive, 9_007_199_254_740_993)
    }

    func testValidateCommonEnvelopeRejectsUnexpectedOuterKeysAndWrongOperationDiscriminator() throws {
        let extraOuter = #"{"protocol_version":1,"request_id":"vip-ext-1","status":"OK","injected":true,"result":{"status":"OK","candidates":[]}}"#
        XCTAssertThrowsError(try BridgeWireCodec.validateCommonEnvelope(
            rawLineBytes: Data(extraOuter.utf8),
            expectedRequestID: "vip-ext-1"
        )) { err in
            guard case BridgeError.protocolViolation(.contradictoryEnvelope) = err else {
                return XCTFail("Expected contradictoryEnvelope for unexpected outer key, got \(err)")
            }
        }

        let query = "ballet"
        let querySHA = BridgeWireCodec.sha256Hex(query)
        let wrongOp = #"{"protocol_version":1,"request_id":"vip-op-1","status":"OK","result":{"status":"OK","operation":"wrong-operation","query_id":"q-1","snapshot_sha256":"\#(String(repeating: "1", count: 64))","query_sha256":"\#(querySHA)","compatibility_sha256":"\#(String(repeating: "2", count: 64))","hits":[]}}"#
        let env = try BridgeWireCodec.validateCommonEnvelope(
            rawLineBytes: Data(wrongOp.utf8),
            expectedRequestID: "vip-op-1"
        )
        let req = TypedBridgeRequest(operation: .searchPersonalLocalLibrary, arguments: ["query": .string(query)])
        XCTAssertThrowsError(try BridgeWireCodec.validateOperationPayload(envelope: env, request: req)) { err in
            guard case BridgeError.protocolViolation(.invalidOperationPayload) = err else {
                return XCTFail("Expected invalidOperationPayload for wrong operation discriminator, got \(err)")
            }
        }
    }
}
