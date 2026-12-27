import XCTest
import CoreMedia
import AppKit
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

        let launch = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ["PATH": "/usr/bin", "VIP_WORKSPACE": "/isolated/workspace"]
        )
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
        let syntheticLaunch = try makeBridgeLaunchConfiguration(
            settings: syntheticSettings,
            parentEnvironment: ["VIP_WORKSPACE": "/isolated/workspace"]
        )
        XCTAssertTrue(syntheticLaunch.arguments.contains("--fake-embedder"))
        XCTAssertFalse(syntheticLaunch.arguments.contains("--actual-pilot-retrieval-config"))
    }

    func testPersonalLocalConfigurationParsesAndLaunchesWithoutPilotDigest() throws {
        let parsed = try XCTUnwrap(CoreBridgeStartupConfiguration.parse(arguments: [
            "--python-path", "/trusted/bin/python3",
            "--project-root", "/trusted/project",
            "--manifest-path", "/trusted/manifest.json",
            "--index-root", "/trusted/index",
            "--personal-local-retrieval-config", "/trusted/personal-local.json",
        ]))
        XCTAssertEqual(parsed.personalLocalRetrievalConfiguration,
                       PersonalLocalRetrievalStartupConfiguration(configPath: "/trusted/personal-local.json"))
        XCTAssertNil(parsed.actualPilotRetrievalConfiguration)

        let settings = BridgeStartupSettings(
            pythonPath: "/trusted/bin/python3", projectRoot: "/trusted/project",
            manifestPath: "/trusted/manifest.json", indexRoot: "/trusted/index",
            personalLocalRetrievalConfiguration: PersonalLocalRetrievalStartupConfiguration(
                configPath: "/trusted/personal-local.json"
            )
        )
        let launch = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ["VIP_WORKSPACE": "/isolated/workspace"]
        )
        XCTAssertTrue(launch.arguments.contains("--personal-local-retrieval-config"))
        XCTAssertTrue(launch.arguments.contains("/trusted/personal-local.json"))
        XCTAssertFalse(launch.arguments.contains("--expected-actual-pilot-retrieval-config-sha256"))
        XCTAssertFalse(launch.arguments.contains("--fake-embedder"))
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

    private func makeMinimalValidJPEGData() throws -> Data {
        let rep = try XCTUnwrap(NSBitmapImageRep(
            bitmapDataPlanes: nil,
            pixelsWide: 6,
            pixelsHigh: 4,
            bitsPerSample: 8,
            samplesPerPixel: 4,
            hasAlpha: true,
            isPlanar: false,
            colorSpaceName: .deviceRGB,
            bytesPerRow: 0,
            bitsPerPixel: 0
        ))
        let data = try XCTUnwrap(rep.representation(using: .jpeg, properties: [.compressionFactor: 0.8]))
        XCTAssertLessThanOrEqual(data.count, CachedPreviewByteAdmission.maximumBytes)
        return data
    }

    @MainActor
    func testActualPilotMediaAcceptSnapshotAndWindowIdentityPreserveExactCoordinates() throws {
        let querySHA = String(repeating: "1", count: 64)
        let snapshotSHA = String(repeating: "2", count: 64)
        let compatibilitySHA = String(repeating: "3", count: 64)

        // Supports nested media_accept_snapshot payload
        let nestedJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-ap-snap",
          "status": "OK",
          "result": {
            "status": "OK",
            "generation_id": "pilot-gen-20261219",
            "revision_id": "pilot-rev-001",
            "video_space_id": "eg2-pilot-space-v1",
            "media_accept_snapshot": {
              "query_id": "q-d24-001",
              "query_sha256": "\(querySHA)",
              "snapshot_sha256": "\(snapshotSHA)",
              "compatibility_sha256": "\(compatibilitySHA)",
              "accepted_hit_count": 1
            },
            "hits": [
              {
                "rank": 1,
                "score": 0.690915,
                "row_id": 4,
                "expected_ordinal": 4,
                "window_fingerprint": "\(validWindowFingerprint)",
                "source_sha256": "\(validSourceSHA256)",
                "occurrence_bindings": [
                  {
                    "occurrence_id": "c11-occ-04-0611d1b98eb8",
                    "source_revision_id": "sha256:\(validSourceSHA256)"
                  }
                ],
                "stream_index": 0,
                "start_pts": 122880,
                "end_pts_exclusive": 245760,
                "timebase_num": 1,
                "timebase_den": 15360,
                "evidence_class": "MATCHED"
              },
              {
                "rank": 2,
                "score": 0.501,
                "window_fingerprint": "\(String(repeating: "d", count: 64))",
                "source_sha256": "\(validSourceSHA256)",
                "occurrence_bindings": [],
                "stream_index": 0,
                "start_pts": 245760,
                "end_pts_exclusive": 368640,
                "timebase_num": 1,
                "timebase_den": 15360,
                "evidence_class": "MATCHED"
              }
            ]
          }
        }
        """.data(using: .utf8)!

        let envelope = try decodeActualPilotVideoSearchResponse(
            from: nestedJSON, expectedRequestID: "vip-ap-snap", requestedTopK: 10
        )
        let snapshot = try XCTUnwrap(envelope.result?.resolvedMediaAcceptSnapshot)
        XCTAssertEqual(snapshot.query_id, "q-d24-001")
        XCTAssertEqual(snapshot.query_sha256, querySHA)
        XCTAssertEqual(snapshot.snapshot_sha256, snapshotSHA)
        XCTAssertEqual(snapshot.compatibility_sha256, compatibilitySHA)

        let model = DiscoveryModel()
        model.retrievalMode = .video

        // Unacknowledged search fails closed for saving even when a collection is selected
        let collection = BridgeCollection(
            collection_id: "col-d24-1",
            title: "D24 Real Ballet Moments",
            created_at: "2026-12-19T00:00:00Z",
            updated_at: "2026-12-19T00:00:00Z"
        )
        model.selectedCollection = collection
        model.applySearchResponse(envelope, forMode: .video, settings: model.startupSettings)
        XCTAssertEqual(model.videoHits.count, 2)
        XCTAssertFalse(model.canSaveActualPilotVideoHit(model.videoHits[0]))

        // Acknowledged search enables saving for binding-eligible hit only
        model.applySearchResponse(
            envelope,
            forMode: .video,
            settings: model.startupSettings,
            acknowledgedActualPilotSnapshot: snapshot
        )
        let eligibleHit = model.videoHits[0]
        let ineligibleHit = model.videoHits[1]
        XCTAssertTrue(model.canSaveActualPilotVideoHit(eligibleHit))
        XCTAssertFalse(model.canSaveActualPilotVideoHit(ineligibleHit))

        let identity = try XCTUnwrap(model.actualPilotWindowHitIdentity(eligibleHit, snapshot: snapshot))
        XCTAssertEqual(identity["query_id"] as? String, "q-d24-001")
        XCTAssertEqual(identity["query_sha256"] as? String, querySHA)
        XCTAssertEqual(identity["snapshot_sha256"] as? String, snapshotSHA)
        XCTAssertEqual(identity["compatibility_sha256"] as? String, compatibilitySHA)
        XCTAssertEqual(identity["generation_id"] as? String, "pilot-gen-20261219")
        XCTAssertEqual(identity["revision_id"] as? String, "pilot-rev-001")
        XCTAssertEqual(identity["row_id"] as? Int, 4)
        XCTAssertEqual(identity["expected_ordinal"] as? Int, 4)
        XCTAssertEqual(identity["window_fingerprint"] as? String, validWindowFingerprint)
        XCTAssertEqual(identity["occurrence_id"] as? String, "c11-occ-04-0611d1b98eb8")
        XCTAssertEqual(identity["source_revision_id"] as? String, "sha256:\(validSourceSHA256)")
        XCTAssertEqual(identity["source_sha256"] as? String, validSourceSHA256)
        XCTAssertEqual(identity["stream_index"] as? Int, 0)
        XCTAssertEqual(identity["start_pts"] as? Int, 122_880)
        XCTAssertEqual(identity["end_pts_exclusive"] as? Int, 245_760)
        XCTAssertEqual(identity["timebase_num"] as? Int, 1)
        XCTAssertEqual(identity["timebase_den"] as? Int, 15_360)

        // Deselecting collection disables saving
        model.selectedCollection = nil
        XCTAssertFalse(model.canSaveActualPilotVideoHit(eligibleHit))

        // Mode change clears acknowledged snapshot
        model.selectedCollection = collection
        model.retrievalMode = .dense
        XCTAssertNil(model.acknowledgedActualPilotSnapshot)

        // Supports bridge.py stage_actual_pilot_response authority_receipt + profile_fingerprint format
        let authorityReceiptJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-ap-receipt",
          "status": "OK",
          "result": {
            "status": "OK",
            "generation_id": "pilot-gen-20261219",
            "revision_id": "pilot-rev-001",
            "video_space_id": "eg2-pilot-space-v1",
            "profile_fingerprint": "\(compatibilitySHA)",
            "runtime_mode": "REAL_EG2",
            "authority_receipt": {
              "authority_id": "run-d24-receipt-01",
              "authority_sha256": "\(String(repeating: "7", count: 64))",
              "admission_receipt_sha256": "\(snapshotSHA)",
              "query_sha256": "\(querySHA)"
            },
            "hits": [
              {
                "rank": 1,
                "score": 0.690915,
                "window_fingerprint": "\(validWindowFingerprint)",
                "source_sha256": "\(validSourceSHA256)",
                "occurrence_bindings": [
                  {
                    "occurrence_id": "c11-occ-04-0611d1b98eb8",
                    "source_revision_id": "sha256:\(validSourceSHA256)",
                    "authorization_ref": "auth-ref-1",
                    "temporal_binding_sha256": "\(String(repeating: "8", count: 64))"
                  }
                ],
                "stream_index": 0,
                "start_pts": 122880,
                "end_pts_exclusive": 245760,
                "timebase_num": 1,
                "timebase_den": 15360,
                "evidence_class": "MATCHED"
              }
            ]
          }
        }
        """.data(using: .utf8)!
        let receiptEnvelope = try decodeActualPilotVideoSearchResponse(
            from: authorityReceiptJSON, expectedRequestID: "vip-ap-receipt", requestedTopK: 10
        )
        let resolvedReceiptSnapshot = try XCTUnwrap(receiptEnvelope.result?.resolvedMediaAcceptSnapshot)
        XCTAssertEqual(resolvedReceiptSnapshot.query_id, "run-d24-receipt-01")
        XCTAssertEqual(resolvedReceiptSnapshot.query_sha256, querySHA)
        XCTAssertEqual(resolvedReceiptSnapshot.snapshot_sha256, snapshotSHA)
        XCTAssertEqual(resolvedReceiptSnapshot.compatibility_sha256, compatibilitySHA)
    }

    @MainActor
    func testVideoHitCachedPreviewAdmissionAndFailClosedBehavior() throws {
        let model = DiscoveryModel()
        model.retrievalMode = .video
        let hit = BridgeVideoHit(
            rank: 1,
            score: 0.691,
            representation_kind: "VIDEO_WINDOW",
            generation_id: "pilot-gen-20261219",
            revision_id: "pilot-rev-001",
            video_space_id: "eg2-pilot-space-v1",
            vector_row_id: 0,
            expected_ordinal: 0,
            window_fingerprint: validWindowFingerprint,
            source_sha256: validSourceSHA256,
            stream_index: 0,
            start_pts: 122_880,
            end_pts_exclusive: 245_760,
            timebase_num: 1,
            timebase_den: 15_360,
            evidence_class: "MATCHED",
            binding_eligible: true,
            occurrence_id: "c11-occ-04-0611d1b98eb8",
            source_revision_id: "sha256:\(validSourceSHA256)",
            occurrence_bindings: [
                BridgeVideoOccurrenceBinding(
                    occurrence_id: "c11-occ-04-0611d1b98eb8",
                    source_revision_id: "sha256:\(validSourceSHA256)"
                )
            ]
        )

        // Default state before load fails closed to unavailable
        XCTAssertNil(model.videoHitPreviewImage(for: hit))
        XCTAssertEqual(model.videoHitPreviewStatus(for: hit), "VIDEO_WINDOW preview unavailable")

        // Admitted CONTACT_SHEET preview renders cleanly
        let jpegBase64 = try makeMinimalValidJPEGData().base64EncodedString()
        let admittedContactSheetJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-prev-1",
          "status": "OK",
          "result": {
            "status": "OK",
            "availability": "AVAILABLE",
            "preview_kind": "CONTACT_SHEET",
            "stream_index": 0,
            "layout": "3x2",
            "frame_count": 6,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "preview_bytes_base64": "\(jpegBase64)"
          }
        }
        """.data(using: .utf8)!
        XCTAssertTrue(model.applyVideoHitPreviewResponse(
            data: admittedContactSheetJSON, for: hit, requestedKind: "CONTACT_SHEET"
        ))
        XCTAssertNotNil(model.videoHitPreviewImage(for: hit))
        XCTAssertTrue(model.videoHitPreviewStatus(for: hit).contains("contact sheet"))

        // Revision mismatch fails closed and clears previously cached preview
        let mismatchedRevisionJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-prev-2",
          "status": "OK",
          "result": {
            "status": "OK",
            "availability": "AVAILABLE",
            "source_revision_id": "sha256:\(String(repeating: "9", count: 64))",
            "preview_kind": "CONTACT_SHEET",
            "stream_index": 0,
            "layout": "3x2",
            "frame_count": 6,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "preview_bytes_base64": "\(jpegBase64)"
          }
        }
        """.data(using: .utf8)!
        XCTAssertFalse(model.applyVideoHitPreviewResponse(
            data: mismatchedRevisionJSON, for: hit, requestedKind: "CONTACT_SHEET"
        ))
        XCTAssertNil(model.videoHitPreviewImage(for: hit))
        XCTAssertEqual(model.videoHitPreviewStatus(for: hit), "VIDEO_WINDOW preview unavailable")

        // Absent cache fails closed
        let unavailableJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-prev-3",
          "status": "UNAVAILABLE",
          "result": {
            "status": "UNAVAILABLE",
            "availability": "UNAVAILABLE",
            "preview_kind": "CONTACT_SHEET",
            "preview_bytes_base64": null,
            "error_code": "CACHED_PREVIEW_UNAVAILABLE"
          }
        }
        """.data(using: .utf8)!
        XCTAssertFalse(model.applyVideoHitPreviewResponse(
            data: unavailableJSON, for: hit, requestedKind: "CONTACT_SHEET"
        ))
        XCTAssertNil(model.videoHitPreviewImage(for: hit))
        XCTAssertEqual(model.videoHitPreviewStatus(for: hit), "VIDEO_WINDOW preview unavailable")

        // Unreadable bytes fail closed
        let corruptedBytesJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-prev-4",
          "status": "OK",
          "result": {
            "status": "OK",
            "availability": "AVAILABLE",
            "preview_kind": "FILMSTRIP",
            "stream_index": 0,
            "layout": "6x1",
            "frame_count": 6,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "preview_bytes_base64": "bm90LWEtanBlZw=="
          }
        }
        """.data(using: .utf8)!
        XCTAssertFalse(model.applyVideoHitPreviewResponse(
            data: corruptedBytesJSON, for: hit, requestedKind: "FILMSTRIP"
        ))
        XCTAssertNil(model.videoHitPreviewImage(for: hit))
        XCTAssertEqual(model.videoHitPreviewStatus(for: hit), "VIDEO_WINDOW preview unavailable")

        // Admitted FILMSTRIP preview renders cleanly
        let admittedFilmstripJSON = """
        {
          "protocol_version": 1,
          "request_id": "vip-prev-5",
          "status": "OK",
          "result": {
            "status": "OK",
            "availability": "AVAILABLE",
            "preview_kind": "FILMSTRIP",
            "stream_index": 0,
            "layout": "6x1",
            "frame_count": 6,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "preview_bytes_base64": "\(jpegBase64)"
          }
        }
        """.data(using: .utf8)!
        XCTAssertTrue(model.applyVideoHitPreviewResponse(
            data: admittedFilmstripJSON, for: hit, requestedKind: "FILMSTRIP"
        ))
        XCTAssertNotNil(model.videoHitPreviewImage(for: hit))
        XCTAssertTrue(model.videoHitPreviewStatus(for: hit).contains("filmstrip"))
    }
}
