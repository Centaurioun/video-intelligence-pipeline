import XCTest
import CoreMedia
@testable import VIPDesktop

final class ActualPilotRetrievalTests: XCTestCase {
    private let validConfigSHA256 = String(repeating: "a", count: 64)
    private let validSourceSHA256 = String(repeating: "b", count: 64)
    private let validWindowFingerprint = String(repeating: "c", count: 64)

    func testValidActualPilotCLIFlagsParseIntoCoreBridgeStartupConfiguration() throws {
        let arguments = [
            "/Applications/VIPDesktop.app/Contents/MacOS/VIPDesktop",
            "--python-path", "/trusted/bin/python3",
            "--project-root", "/trusted/project",
            "--manifest-path", "/trusted/manifest.json",
            "--index-root", "/trusted/index",
            "--actual-pilot-retrieval-config", "/trusted/actual-pilot-config.json",
            "--expected-actual-pilot-retrieval-config-sha256", validConfigSHA256,
        ]

        let parsed = try XCTUnwrap(CoreBridgeStartupConfiguration.parse(arguments: arguments))
        XCTAssertEqual(parsed.pythonPath, "/trusted/bin/python3")
        XCTAssertEqual(parsed.projectRoot, "/trusted/project")
        XCTAssertEqual(parsed.manifestPath, "/trusted/manifest.json")
        XCTAssertEqual(parsed.indexRoot, "/trusted/index")
        XCTAssertEqual(
            parsed.actualPilotRetrievalConfiguration,
            ActualPilotRetrievalStartupConfiguration(
                configPath: "/trusted/actual-pilot-config.json",
                expectedConfigSHA256: validConfigSHA256
            )
        )
    }

    @MainActor
    func testDiscoveryModelInitializesActualPilotConfigurationAndSelectsVideoMode() {
        let model = DiscoveryModel(launcherArguments: [
            "--python-path", "/trusted/bin/python3",
            "--project-root", "/trusted/project",
            "--manifest-path", "/trusted/manifest.json",
            "--index-root", "/trusted/index",
            "--actual-pilot-retrieval-config", "/trusted/actual-pilot-config.json",
            "--expected-actual-pilot-retrieval-config-sha256", validConfigSHA256,
        ])

        XCTAssertEqual(
            model.startupSettings.actualPilotRetrievalConfiguration,
            ActualPilotRetrievalStartupConfiguration(
                configPath: "/trusted/actual-pilot-config.json",
                expectedConfigSHA256: validConfigSHA256
            )
        )
        XCTAssertEqual(model.retrievalMode, .video)
    }

    func testActualPilotCLIParserFailsClosedOnPartialOrInvalidFlags() {
        // Only config path
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--python-path", "/trusted/bin/python3",
            "--actual-pilot-retrieval-config", "/trusted/actual-pilot-config.json",
        ]))

        // Only expected SHA-256
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--python-path", "/trusted/bin/python3",
            "--expected-actual-pilot-retrieval-config-sha256", validConfigSHA256,
        ]))

        // Invalid SHA-256: wrong length
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--actual-pilot-retrieval-config", "/trusted/actual-pilot-config.json",
            "--expected-actual-pilot-retrieval-config-sha256", "deadbeef",
        ]))

        // Invalid SHA-256: uppercase hex rejected (must be 64 lowercase hex chars)
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--actual-pilot-retrieval-config", "/trusted/actual-pilot-config.json",
            "--expected-actual-pilot-retrieval-config-sha256", String(repeating: "A", count: 64),
        ]))

        // Invalid SHA-256: non-hex character
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--actual-pilot-retrieval-config", "/trusted/actual-pilot-config.json",
            "--expected-actual-pilot-retrieval-config-sha256", String(repeating: "g", count: 64),
        ]))

        // Duplicate config flag
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--actual-pilot-retrieval-config", "/trusted/one.json",
            "--actual-pilot-retrieval-config", "/trusted/two.json",
            "--expected-actual-pilot-retrieval-config-sha256", validConfigSHA256,
        ]))
    }

    func testMakeBridgeLaunchConfigurationForwardsActualPilotFlagsAndOmitsFakeEmbedder() throws {
        let actualPilot = ActualPilotRetrievalStartupConfiguration(
            configPath: "/trusted/actual-pilot-config.json",
            expectedConfigSHA256: validConfigSHA256
        )
        let settings = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3",
            projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json",
            indexRoot: "/trusted/index",
            actualPilotRetrievalConfiguration: actualPilot
        )

        let launch = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: ["PATH": "/usr/bin"])
        XCTAssertFalse(launch.arguments.contains("--fake-embedder"))
        XCTAssertTrue(launch.arguments.contains("--actual-pilot-retrieval-config"))
        XCTAssertTrue(launch.arguments.contains("/trusted/actual-pilot-config.json"))
        XCTAssertTrue(launch.arguments.contains("--expected-actual-pilot-retrieval-config-sha256"))
        XCTAssertTrue(launch.arguments.contains(validConfigSHA256))
        XCTAssertEqual(launch.environment["HF_HUB_OFFLINE"], "1")
        XCTAssertEqual(launch.environment["TRANSFORMERS_OFFLINE"], "1")

        // Preserve --fake-embedder for synthetic runs when actualPilotRetrievalConfiguration == nil and usesRealEG2 == false
        let syntheticSettings = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3",
            projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json",
            indexRoot: "/trusted/index"
        )
        let syntheticLaunch = try makeBridgeLaunchConfiguration(settings: syntheticSettings, parentEnvironment: [:])
        XCTAssertTrue(syntheticLaunch.arguments.contains("--fake-embedder"))
        XCTAssertFalse(syntheticLaunch.arguments.contains("--actual-pilot-retrieval-config"))
    }

    func testMakeBridgeLaunchConfigurationRejectsMutualExclusivityViolations() {
        let actualPilot = ActualPilotRetrievalStartupConfiguration(
            configPath: "/trusted/actual-pilot-config.json",
            expectedConfigSHA256: validConfigSHA256
        )

        // Combined with legacy --real-eg2-*
        let withRealEG2 = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3",
            projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json",
            indexRoot: "/trusted/index",
            realEG2ModelRoot: "/trusted/eg2-model",
            actualPilotRetrievalConfiguration: actualPilot
        )
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: withRealEG2, parentEnvironment: [:]))

        // Combined with --local-v2-selected
        let withLocalV2 = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3",
            projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json",
            indexRoot: "/trusted/index",
            localV2Selected: true,
            actualPilotRetrievalConfiguration: actualPilot
        )
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: withLocalV2, parentEnvironment: [:]))

        // Combined with --personal-local-library-*
        let personalLocal = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/auth.json",
            authorizationSHA256: String(repeating: "d", count: 64),
            modelRoot: "/trusted/model",
            modelRevision: "rev-1",
            weightsSHA256: String(repeating: "e", count: 64),
            processorDigest: "processor-sha256:fixture"
        )
        let withPersonalLocal = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3",
            projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json",
            indexRoot: "/trusted/index",
            personalLocalLibrarySearchConfiguration: personalLocal,
            actualPilotRetrievalConfiguration: actualPilot
        )
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: withPersonalLocal, parentEnvironment: [:]))

        // Programmatic invalid SHA-256 also fails closed
        let withBadDigest = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3",
            projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json",
            indexRoot: "/trusted/index",
            actualPilotRetrievalConfiguration: ActualPilotRetrievalStartupConfiguration(
                configPath: "/trusted/actual-pilot-config.json",
                expectedConfigSHA256: "not-valid-sha"
            )
        )
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: withBadDigest, parentEnvironment: [:]))
    }

    func testDecodeActualPilotVideoSearchResponsePreservesIntegerPTSAndRationalTimebases() throws {
        // Verify request encoding accepts search_actual_pilot_video with {"query": ..., "top_k": ...}
        let encodedRequest = try BridgeRequestContract.encode(
            requestID: "vip-ap-1",
            operation: "search_actual_pilot_video",
            arguments: ["query": "arabesque turn", "top_k": 5]
        )
        XCTAssertFalse(encodedRequest.isEmpty)

        // Verify decoding matches Track A1 actual_pilot_search_transport wire format
        // (top-level generation_id/revision_id/video_space_id + occurrence_bindings)
        // and preserves exact integer PTS & rational timebases (1/15360 and 1/30000)
        let responseJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-ap-1",
          "status": "OK",
          "result": {
            "status": "OK",
            "generation_id": "pilot-gen-20261219",
            "revision_id": "pilot-rev-001",
            "video_space_id": "eg2-pilot-space-v1",
            "profile_fingerprint": "\(String(repeating: "f", count: 64))",
            "runtime_mode": "REAL_EG2",
            "hits": [
              {
                "rank": 1,
                "score": 0.9125,
                "window_fingerprint": "\(validWindowFingerprint)",
                "source_sha256": "\(validSourceSHA256)",
                "occurrence_bindings": [
                  {
                    "occurrence_id": "occ-ballet-1",
                    "source_revision_id": "src-rev-ballet-1",
                    "authorization_ref": "auth-1",
                    "temporal_binding_sha256": "\(String(repeating: "e", count: 64))"
                  }
                ],
                "stream_index": 0,
                "start_pts": 153600,
                "end_pts_exclusive": 230400,
                "timebase_num": 1,
                "timebase_den": 15360,
                "evidence_class": "MATCHED"
              },
              {
                "rank": 2,
                "score": 0.845,
                "window_fingerprint": "\(String(repeating: "d", count: 64))",
                "source_sha256": "\(validSourceSHA256)",
                "occurrence_bindings": [],
                "stream_index": 1,
                "start_pts": 900000,
                "end_pts_exclusive": 1050000,
                "timebase_num": 1,
                "timebase_den": 30000,
                "evidence_class": "MATCHED"
              }
            ]
          }
        }
        """.data(using: .utf8)!

        let envelope = try decodeActualPilotVideoSearchResponse(
            from: responseJSON,
            expectedRequestID: "vip-ap-1",
            requestedTopK: 5
        )
        XCTAssertEqual(envelope.status, "OK")
        XCTAssertEqual(envelope.result?.generation_id, "pilot-gen-20261219")
        XCTAssertEqual(envelope.result?.revision_id, "pilot-rev-001")
        let hits = try XCTUnwrap(envelope.result?.hits).map {
            $0.withProvenanceDefaults(
                generationID: envelope.result?.generation_id,
                revisionID: envelope.result?.revision_id,
                videoSpaceID: envelope.result?.video_space_id
            )
        }
        XCTAssertEqual(hits.count, 2)

        let first = hits[0]
        XCTAssertEqual(first.rank, 1)
        XCTAssertEqual(first.score, 0.9125, accuracy: 1e-6)
        XCTAssertEqual(first.start_pts, 153_600)
        XCTAssertEqual(first.end_pts_exclusive, 230_400)
        XCTAssertEqual(first.timebase_num, 1)
        XCTAssertEqual(first.timebase_den, 15_360)
        XCTAssertEqual(first.source_sha256, validSourceSHA256)
        XCTAssertEqual(first.stream_index, 0)
        XCTAssertEqual(first.window_fingerprint, validWindowFingerprint)
        XCTAssertEqual(first.evidence_class, "MATCHED")
        XCTAssertEqual(first.generation_id, "pilot-gen-20261219")
        XCTAssertEqual(first.revision_id, "pilot-rev-001")
        XCTAssertEqual(first.occurrence_id, "occ-ballet-1")
        XCTAssertEqual(first.source_revision_id, "src-rev-ballet-1")
        XCTAssertTrue(first.canRequestOriginalPlayback)

        let firstCMTime = try XCTUnwrap(sourcePTSAsCMTime(
            pts: first.start_pts, timebaseNumerator: first.timebase_num, timebaseDenominator: first.timebase_den
        ))
        XCTAssertEqual(CMTimeGetSeconds(firstCMTime), 10.0, accuracy: 1e-9)

        let second = hits[1]
        XCTAssertEqual(second.rank, 2)
        XCTAssertEqual(second.start_pts, 900_000)
        XCTAssertEqual(second.end_pts_exclusive, 1_050_000)
        XCTAssertEqual(second.timebase_num, 1)
        XCTAssertEqual(second.timebase_den, 30_000)
        XCTAssertEqual(second.stream_index, 1)
        XCTAssertFalse(second.canRequestOriginalPlayback)

        let secondCMTime = try XCTUnwrap(sourcePTSAsCMTime(
            pts: second.start_pts, timebaseNumerator: second.timebase_num, timebaseDenominator: second.timebase_den
        ))
        XCTAssertEqual(CMTimeGetSeconds(secondCMTime), 30.0, accuracy: 1e-9)

        // Float PTS must be rejected fail-closed
        let floatPTSJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-ap-float",
          "status": "OK",
          "result": {
            "status": "OK",
            "hits": [
              {
                "rank": 1,
                "score": 0.9,
                "generation_id": "pilot-gen",
                "revision_id": "pilot-rev",
                "window_fingerprint": "\(validWindowFingerprint)",
                "source_sha256": "\(validSourceSHA256)",
                "stream_index": 0,
                "start_pts": 153600.5,
                "end_pts_exclusive": 230400,
                "timebase_num": 1,
                "timebase_den": 15360,
                "evidence_class": "MATCHED"
              }
            ]
          }
        }
        """.data(using: .utf8)!
        XCTAssertThrowsError(try decodeActualPilotVideoSearchResponse(
            from: floatPTSJSON, expectedRequestID: "vip-ap-float", requestedTopK: 5
        ))
    }
}
