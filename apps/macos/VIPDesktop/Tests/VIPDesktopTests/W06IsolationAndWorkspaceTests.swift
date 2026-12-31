import AVFoundation
import CryptoKit
import XCTest
@testable import VIPDesktop

private final class StubBridgeChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var currentConfig: BridgeLaunchConfiguration?
    private var currentGen: UUID?
    private var queuedPayloads: [[String: Any]] = []
    private(set) var recordedRequests: [[String: Any]] = []
    private(set) var launchConfigurations: [BridgeLaunchConfiguration] = []

    var isRunning: Bool {
        lock.lock()
        defer { lock.unlock() }
        return running
    }

    func enqueueResponse(_ result: [String: Any], envelopeStatus: String = "OK") {
        lock.lock()
        queuedPayloads.append(["envelopeStatus": envelopeStatus, "result": result])
        lock.unlock()
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock()
        defer { lock.unlock() }
        if running, currentConfig == configuration, let currentGen {
            return currentGen
        }
        running = true
        currentConfig = configuration
        currentGen = generation
        launchConfigurations.append(configuration)
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let obj = try JSONSerialization.jsonObject(with: request) as? [String: Any] ?? [:]
        lock.lock()
        recordedRequests.append(obj)
        lock.unlock()
    }

    func readChunk(generation: UUID) throws -> Data {
        lock.lock()
        let lastReq = recordedRequests.last
        let item = queuedPayloads.isEmpty ? nil : queuedPayloads.removeFirst()
        lock.unlock()

        let requestID = (lastReq?["request_id"] as? String) ?? "req-1"
        let envelopeStatus = (item?["envelopeStatus"] as? String) ?? "OK"
        let result = (item?["result"] as? [String: Any]) ?? ["status": "OK"]
        let envelope: [String: Any] = [
            "protocol_version": 1,
            "request_id": requestID,
            "status": envelopeStatus,
            "result": result,
        ]
        var data = try JSONSerialization.data(withJSONObject: envelope)
        data.append(0x0a)
        return data
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock()
        running = false
        lock.unlock()
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock()
        running = false
        currentConfig = nil
        currentGen = nil
        lock.unlock()
        return true
    }
}

private actor PersonalCollectionTestGate {
    private var releaseContinuation: CheckedContinuation<Void, Never>?
    private var arrivalContinuation: CheckedContinuation<Void, Never>?

    func block() async {
        await withCheckedContinuation { continuation in
            releaseContinuation = continuation
            arrivalContinuation?.resume()
            arrivalContinuation = nil
        }
    }

    func waitUntilBlocked() async {
        if releaseContinuation != nil { return }
        await withCheckedContinuation { arrivalContinuation = $0 }
    }

    func release() {
        releaseContinuation?.resume()
        releaseContinuation = nil
    }
}

final class W06IsolationAndWorkspaceTests: XCTestCase {
    @MainActor
    private func waitUntilIdle(_ model: DiscoveryModel, timeout: TimeInterval = 3) async {
        let deadline = Date().addingTimeInterval(timeout)
        while model.isWorking && Date() < deadline {
            try? await Task.sleep(for: .milliseconds(10))
        }
    }

    func testIsolatedPreferencesResolutionNeverTouchesStandardDefaults() {
        XCTAssertTrue(
            resolveWorkspacePreferenceDefaults(arguments: ["VIPDesktop"], environment: [:]) === UserDefaults.standard
        )
        XCTAssertNil(
            resolveWorkspacePreferenceDefaults(arguments: ["VIPDesktop", "--ephemeral-preferences"], environment: [:])
        )
        XCTAssertNil(
            resolveWorkspacePreferenceDefaults(arguments: ["VIPDesktop"], environment: ["VIP_EPHEMERAL_PREFERENCES": "1"])
        )
        XCTAssertNil(
            resolveWorkspacePreferenceDefaults(
                arguments: ["VIPDesktop", "--isolated-preferences-suite", "ephemeral"],
                environment: [:]
            )
        )
        XCTAssertNil(
            resolveWorkspacePreferenceDefaults(
                arguments: ["VIPDesktop"],
                environment: ["VIP_ISOLATED_PREFERENCES_SUITE": "in-memory"]
            )
        )
        // Missing/empty/standard-domain suite names fail safe to nil (ephemeral), never .standard.
        XCTAssertNil(
            resolveWorkspacePreferenceDefaults(
                arguments: ["VIPDesktop", "--isolated-preferences-suite"],
                environment: [:]
            )
        )
        XCTAssertNil(
            resolveWorkspacePreferenceDefaults(
                arguments: ["VIPDesktop", "--isolated-preferences-suite", "NSGlobalDomain"],
                environment: [:]
            )
        )

        let suiteName = "org.centaurioun.vip.w06.test.\(UUID().uuidString)"
        defer { UserDefaults.standard.removePersistentDomain(forName: suiteName) }
        let isolated = resolveWorkspacePreferenceDefaults(
            arguments: ["VIPDesktop", "--isolated-preferences-suite", suiteName],
            environment: [:]
        )
        XCTAssertNotNil(isolated)
        XCTAssertFalse(isolated === UserDefaults.standard)

        let envIsolated = resolveWorkspacePreferenceDefaults(
            arguments: ["VIPDesktop"],
            environment: ["VIP_ISOLATED_PREFERENCES_SUITE": suiteName]
        )
        XCTAssertNotNil(envIsolated)
        XCTAssertFalse(envIsolated === UserDefaults.standard)
    }

    func testWorkspaceModeHonorsVIPWorkspaceAndRequiresExplicitOptInForHostFallback() throws {
        let baseSettings = BridgeStartupSettings(
            manifestPath: "/isolated/manifest.json",
            indexRoot: "/isolated/index"
        )

        // Default without VIP_WORKSPACE, workspaceRoot, or explicit host fallback must fail closed.
        XCTAssertThrowsError(
            try makeBridgeLaunchConfiguration(settings: baseSettings, parentEnvironment: [:])
        ) { error in
            guard case BridgeError.invalidArguments = error else {
                return XCTFail("Expected BridgeError.invalidArguments, got \(error)")
            }
        }

        // Explicit VIP_WORKSPACE env var selects that isolated workspace launcher.
        let envLaunch = try makeBridgeLaunchConfiguration(
            settings: baseSettings,
            parentEnvironment: ["VIP_WORKSPACE": "/private/tmp/vip-ws-1", "PATH": "/usr/bin"]
        )
        XCTAssertEqual(envLaunch.executable, "/bin/sh")
        XCTAssertEqual(envLaunch.arguments.prefix(2), ["/private/tmp/vip-ws-1/runtime/current/launchers/vip-runtime.sh", "desktop"])
        XCTAssertEqual(envLaunch.environment["VIP_WORKSPACE"], "/private/tmp/vip-ws-1")

        // Relative VIP_WORKSPACE fails closed.
        XCTAssertThrowsError(
            try makeBridgeLaunchConfiguration(
                settings: baseSettings,
                parentEnvironment: ["VIP_WORKSPACE": "relative/ws"]
            )
        )

        // Explicit CLI --workspace-root and Info.plist VIPWorkspaceRoot work without personal-desktop.
        let parsed = try XCTUnwrap(CoreBridgeStartupConfiguration.parse(arguments: [
            "--workspace-root", "/private/tmp/cli-ws",
            "--manifest-path", "/isolated/manifest.json",
            "--index-root", "/isolated/index",
        ]))
        XCTAssertEqual(parsed.workspaceRoot, "/private/tmp/cli-ws")

        var cliSettings = baseSettings
        cliSettings.workspaceRoot = parsed.workspaceRoot
        let cliLaunch = try makeBridgeLaunchConfiguration(
            settings: cliSettings,
            parentEnvironment: ["VIP_WORKSPACE": "/private/tmp/ignored-env"]
        )
        XCTAssertEqual(cliLaunch.executable, "/bin/sh")
        XCTAssertEqual(cliLaunch.arguments.prefix(2), ["/private/tmp/cli-ws/runtime/current/launchers/vip-runtime.sh", "desktop"])
        XCTAssertEqual(cliLaunch.environment["VIP_WORKSPACE"], "/private/tmp/cli-ws")

        let plistLaunch = try makeBridgeLaunchConfiguration(
            settings: baseSettings,
            parentEnvironment: [:],
            bundleWorkspace: nil,
            bundleWorkspaceRoot: "/private/tmp/plist-ws"
        )
        XCTAssertEqual(plistLaunch.executable, "/bin/sh")
        XCTAssertEqual(plistLaunch.arguments.prefix(2), ["/private/tmp/plist-ws/runtime/current/launchers/vip-runtime.sh", "desktop"])
        XCTAssertEqual(plistLaunch.environment["VIP_WORKSPACE"], "/private/tmp/plist-ws")

        // Reject VIP_CP05_FIXTURE in Workspace launcher mode.
        XCTAssertThrowsError(
            try makeBridgeLaunchConfiguration(
                settings: cliSettings,
                parentEnvironment: ["VIP_CP05_FIXTURE": "/private/tmp/vip-generated-abc"]
            )
        )
    }

    func testPersonalLibraryOnAppearSkipsEagerLoadOutsidePersonalMode() {
        let normalSettings = BridgeStartupSettings()
        XCTAssertTrue(
            PersonalLibraryManagementView.shouldEagerlyLoadPersonalLibraries(
                bundleWorkspace: "/personal/ws",
                settings: normalSettings,
                environment: [:]
            )
        )
        XCTAssertFalse(
            PersonalLibraryManagementView.shouldEagerlyLoadPersonalLibraries(
                bundleWorkspace: nil,
                settings: normalSettings,
                environment: [:]
            )
        )
        var devSettings = BridgeStartupSettings()
        devSettings.developmentRuntimeOverride = true
        XCTAssertFalse(
            PersonalLibraryManagementView.shouldEagerlyLoadPersonalLibraries(
                bundleWorkspace: "/personal/ws",
                settings: devSettings,
                environment: [:]
            )
        )
        var wsSettings = BridgeStartupSettings()
        wsSettings.workspaceRoot = "/isolated/ws"
        XCTAssertFalse(
            PersonalLibraryManagementView.shouldEagerlyLoadPersonalLibraries(
                bundleWorkspace: "/personal/ws",
                settings: wsSettings,
                environment: [:]
            )
        )
        #if DEBUG
        XCTAssertFalse(
            PersonalLibraryManagementView.shouldEagerlyLoadPersonalLibraries(
                bundleWorkspace: "/personal/ws",
                settings: normalSettings,
                environment: ["VIP_CP05_FIXTURE": "/private/tmp/vip-generated-abc"]
            )
        )
        #endif
    }

    @MainActor
    func testSyntheticRecoveryConfigStartupAuthorizationAndLaunchForwarding() async throws {
        // Malformed recovery configs fail closed and do not authorize reconciliation.
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: ["--synthetic-recovery-config", "relative/recovery.json"]))
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: ["--synthetic-recovery-config", "/tmp/../escape/recovery.json"]))
        XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: [
            "--synthetic-recovery-config", "/trusted/a.json",
            "--synthetic-recovery-config", "/trusted/b.json",
        ]))

        let malformedModel = DiscoveryModel(launcherArguments: [
            "--synthetic-recovery-config", "relative/recovery.json",
        ])
        XCTAssertFalse(malformedModel.indexReconciliationAuthorizedAtStartup)

        let child = StubBridgeChild()
        child.enqueueResponse([
            "status": "OK",
            "index_evidence_state": "BOUND",
            "source_count": 1,
            "activation_state": "STATUS_ONLY",
            "mutation_capability": "AUTHORIZED_SYNTHETIC_RECOVERY",
            "reconciliation_preview": [],
        ])
        child.enqueueResponse([
            "status": "OK",
            "operation_count": 1,
            "complete_count": 1,
            "deferred_count": 0,
        ])
        child.enqueueResponse([
            "status": "OK",
            "index_evidence_state": "BOUND",
            "source_count": 1,
            "activation_state": "STATUS_ONLY",
            "mutation_capability": "AUTHORIZED_SYNTHETIC_RECOVERY",
            "reconciliation_preview": [],
        ])

        let model = DiscoveryModel(
            launcherArguments: [
                "--workspace-root", "/isolated/ws",
                "--manifest-path", "/isolated/manifest.json",
                "--index-root", "/isolated/index",
                "--synthetic-recovery-config", "/isolated/recovery.json",
            ],
            bridge: PythonBridge(controller: child)
        )
        XCTAssertTrue(model.indexReconciliationAuthorizedAtStartup)
        let launch = try makeBridgeLaunchConfiguration(settings: model.startupSettings, parentEnvironment: [:])
        XCTAssertTrue(launch.arguments.contains("--synthetic-recovery-config"))
        XCTAssertTrue(launch.arguments.contains("/isolated/recovery.json"))

        model.loadIndexManager()
        await waitUntilIdle(model)
        XCTAssertEqual(model.indexMutationCapability, "AUTHORIZED_SYNTHETIC_RECOVERY")

        model.reconcileIndex()
        await waitUntilIdle(model)
        XCTAssertTrue(child.recordedRequests.contains { $0["operation"] as? String == "index_manager_reconcile" })
    }

    @MainActor
    func testWorkspaceInteractionsWorkWithoutPythonPathAndProjectRoot() async throws {
        let child = StubBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: [
                "--workspace-root", "/isolated/ws",
                "--manifest-path", "/isolated/manifest.json",
                "--index-root", "/isolated/index",
            ],
            bridge: PythonBridge(controller: child)
        )
        XCTAssertTrue(model.pythonPath.isEmpty)
        XCTAssertTrue(model.projectRoot.isEmpty)

        // 1. select(_:)
        child.enqueueResponse([
            "status": "OK",
            "candidate": [
                "candidate_ref": "cand-1",
                "rank": 1,
                "score": 0.9,
                "candidate_type": "POINT",
                "evidence_class": "MATCHED",
            ],
        ])
        let denseCand = try JSONDecoder().decode(
            BridgeCandidate.self,
            from: Data(#"{"candidate_ref":"cand-1","rank":1,"score":0.9,"candidate_type":"POINT","evidence_class":"MATCHED"}"#.utf8)
        )
        model.select(denseCand)
        await waitUntilIdle(model)
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "candidate_detail")
        XCTAssertEqual(model.selectedCandidate?.candidate_ref, "cand-1")

        // 2. similar(mode:)
        child.enqueueResponse([
            "status": "OK",
            "candidates": [],
        ])
        model.similar(mode: "moment")
        await waitUntilIdle(model)
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "similarity")

        // 3. loadVideoHitPreview
        let hit = BridgeVideoHit(
            rank: 1, score: 0.9, representation_kind: "VIDEO_WINDOW",
            generation_id: "g", revision_id: "r", video_space_id: "vs",
            vector_row_id: 0, expected_ordinal: 0,
            window_fingerprint: String(repeating: "a", count: 64),
            source_sha256: String(repeating: "b", count: 64),
            stream_index: 0, start_pts: 0, end_pts_exclusive: 1000,
            timebase_num: 1, timebase_den: 1000,
            evidence_class: "MATCHED", binding_eligible: true,
            occurrence_id: "occ-1", source_revision_id: "rev-1",
            occurrence_bindings: nil
        )
        let pngBase64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2S0AAAAASUVORK5CYII="
        child.enqueueResponse([
            "status": "OK",
            "availability": "AVAILABLE",
            "preview_kind": "CONTACT_SHEET",
            "stream_index": 0,
            "layout": "3x2",
            "frame_count": 6,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "source_revision_id": "rev-1",
            "preview_bytes_base64": pngBase64,
        ])
        model.loadVideoHitPreview(for: hit, kind: "CONTACT_SHEET", userInitiated: true)
        await waitUntilIdle(model)
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "cached_preview_identity")
        XCTAssertNotNil(model.videoHitPreviewImage(for: hit))
    }

    func testCandidateAndVideoHitEvidenceAllowlist() throws {
        // 5-class decode allowlist on BridgeVideoHit and BridgeCandidate
        let validClasses = ["MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"]
        for cls in validClasses {
            let videoJSON = Data("""
            {"rank":1,"score":0.9,"window_fingerprint":"\(String(repeating: "a", count: 64))","source_sha256":"\(String(repeating: "b", count: 64))","stream_index":0,"start_pts":0,"end_pts_exclusive":10,"timebase_num":1,"timebase_den":1,"evidence_class":"\(cls)","binding_eligible":false}
            """.utf8)
            XCTAssertEqual(try JSONDecoder().decode(BridgeVideoHit.self, from: videoJSON).evidence_class, cls)

            let candJSON = Data(#"{"rank":1,"score":0.9,"evidence_class":"\#(cls)"}"#.utf8)
            XCTAssertEqual(try JSONDecoder().decode(BridgeCandidate.self, from: candJSON).evidence_class, cls)
        }
        for invalid in ["NOT_OBSERVED", "UNKNOWN", "", "INFERRED"] {
            let badVideo = Data("""
            {"rank":1,"score":0.9,"window_fingerprint":"\(String(repeating: "a", count: 64))","source_sha256":"\(String(repeating: "b", count: 64))","stream_index":0,"start_pts":0,"end_pts_exclusive":10,"timebase_num":1,"timebase_den":1,"evidence_class":"\(invalid)","binding_eligible":false}
            """.utf8)
            XCTAssertThrowsError(try JSONDecoder().decode(BridgeVideoHit.self, from: badVideo))

            let badCand = Data(#"{"rank":1,"score":0.9,"evidence_class":"\#(invalid)"}"#.utf8)
            XCTAssertThrowsError(try JSONDecoder().decode(BridgeCandidate.self, from: badCand))
        }
    }

    private func savedReference(queryText: String) -> [String: Any] {
        let queryDigest = SHA256.hash(data: Data(queryText.utf8)).map { String(format: "%02x", $0) }.joined()
        return [
            "selection_id": "sel-1",
            "collection_id": "col-1",
            "hit_key": [
                "query_id": "personal:lib-1",
                "query_sha256": queryDigest,
                "snapshot_sha256": String(repeating: "1", count: 64),
                "compatibility_sha256": String(repeating: "2", count: 64),
                "generation_id": "gen-1",
                "revision_id": "rev-1",
                "row_id": 0,
                "expected_ordinal": 0,
                "window_fingerprint": String(repeating: "a", count: 64),
                "occurrence_id": "occ-1",
                "source_revision_id": "src-rev-1",
                "source_sha256": String(repeating: "b", count: 64),
                "stream_index": 0,
                "start_pts": 10,
                "end_pts_exclusive": 20,
                "timebase_num": 1,
                "timebase_den": 30,
            ],
            "original_query": queryText,
            "original_rank": 2,
            "score": 0.92,
            "evidence_class": "MATCHED",
            "created_at": "2026-12-27T00:00:00Z",
        ]
    }

    @MainActor
    func testSavePersonalHitPropagatesProvenanceRefreshesReferencesAndPreservesActiveCollection() async throws {
        // savePersonalHitToCollection validates & passes real query, rank, evidence_class and refreshes savedWindowReferences
        let child = StubBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child)
        )
        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"\(String(repeating: "a", count: 64))","score":0.92,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))

        // Invalid provenance fails closed before bridge write
        do {
            _ = try await model.savePersonalHitToCollection(
                collectionID: "col-1", libraryID: "lib-1", generationID: "gen-1",
                hit: hit, query: "   ", rank: 1, evidenceClass: "MATCHED"
            )
            XCTFail("Empty query must be rejected")
        } catch BridgeError.invalidArguments {}

        do {
            _ = try await model.savePersonalHitToCollection(
                collectionID: "col-1", libraryID: "lib-1", generationID: "gen-1",
                hit: hit, query: "grand jete", rank: 1, evidenceClass: "NOT_OBSERVED"
            )
            XCTFail("NOT_OBSERVED must be rejected")
        } catch BridgeError.invalidArguments {}
        XCTAssertTrue(child.recordedRequests.isEmpty)

        let queryText = "grand jete"
        let refDict = savedReference(queryText: queryText)
        child.enqueueResponse([
            "status": "OK",
            "collection": [
                "collection_id": "col-1",
                "title": "Saved",
                "created_at": "2026-12-27T00:00:00Z",
                "updated_at": "2026-12-27T00:00:00Z",
            ],
            "reference": refDict,
        ])
        child.enqueueResponse([
            "status": "OK",
            "references": [refDict],
        ])

        let savedCol = try await model.savePersonalHitToCollection(
            collectionID: "col-1", libraryID: "lib-1", generationID: "gen-1",
            hit: hit, query: queryText, rank: 2, evidenceClass: "MATCHED"
        )
        XCTAssertEqual(savedCol.collection_id, "col-1")
        let addReq = try XCTUnwrap(child.recordedRequests.first)
        XCTAssertEqual(addReq["operation"] as? String, "collection_add_window")
        let hitArgs = (addReq["arguments"] as? [String: Any])?["hit"] as? [String: Any]
        XCTAssertEqual(hitArgs?["query"] as? String, "grand jete")
        XCTAssertEqual(hitArgs?["rank"] as? Int, 2)
        XCTAssertEqual(hitArgs?["evidence_class"] as? String, "MATCHED")
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "collection_list_references")
        XCTAssertEqual(model.savedWindowReferences.count, 1)
        XCTAssertEqual(model.savedWindowReferences.first?.evidence_class, "MATCHED")
        XCTAssertEqual(model.savedWindowReferences.first?.original_query, "grand jete")
        XCTAssertEqual(model.savedWindowReferences.first?.original_rank, 2)

        // Saving to another collection must not replace the visible collection's references.
        var other = refDict
        other["collection_id"] = "col-2"
        other["selection_id"] = "sel-2"
        child.enqueueResponse(["status": "OK", "reference": other])
        child.enqueueResponse(["status": "OK", "references": [other]])
        _ = try await model.savePersonalHitToCollection(
            collectionID: "col-2", libraryID: "lib-1", generationID: "gen-1",
            hit: hit, query: queryText, rank: 2, evidenceClass: "MATCHED"
        )
        XCTAssertEqual(model.selectedCollection?.collection_id, "col-1")
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["sel-1"])
    }

    @MainActor
    func testHybridCandidateSupportsIdentityPreviewPlaybackSeekAndCandidateRefSaveSimilarity() async throws {
        let child = StubBridgeChild()
        var soughtTimes: [CMTime] = []
        let segment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000))
        )
        let model = DiscoveryModel(
            launcherArguments: [
                "--workspace-root", "/isolated/ws",
                "--manifest-path", "/isolated/manifest.json",
                "--index-root", "/isolated/index",
            ],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, target in
                soughtTimes.append(target)
                return true
            },
            loadPlaybackTrackSegments: { _ in [segment] }
        )

        let hybridJSON = Data(#"{"protocol_version":1,"request_id":"vip-h1","status":"OK","result":{"status":"HYBRID","lexical_state":"AVAILABLE","representation_kind":"POINT","terminology":{"lookup_key":"arabesque","canonical_terms":["arabesque"],"status":"CANONICAL"},"candidates":[{"rank":1,"score":0.032,"point_key":"pk-1","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["arabesque"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}]}}"#.utf8)
        let env = try JSONDecoder().decode(BridgeEnvelope.self, from: hybridJSON)
        model.retrievalMode = .hybrid
        model.applySearchResponse(env, forMode: .hybrid, settings: model.startupSettings)
        let hybridCand = try XCTUnwrap(model.candidates.first)
        model.select(hybridCand)
        XCTAssertEqual(model.selectedCandidate?.id, hybridCand.id)
        XCTAssertEqual(model.previewStatus, "Preview not requested.")

        // Cached preview via cached_preview_identity
        let pngBase64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2S0AAAAASUVORK5CYII="
        child.enqueueResponse([
            "status": "OK",
            "availability": "AVAILABLE",
            "preview_kind": "CONTACT_SHEET",
            "stream_index": 0,
            "layout": "3x2",
            "frame_count": 6,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
            "preview_bytes_base64": pngBase64,
        ])
        model.loadCachedPreview(kind: "CONTACT_SHEET")
        await waitUntilIdle(model)
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "cached_preview_identity")
        XCTAssertNotNil(model.cachedPreviewImage)

        // Playback + P2 seek via source_identity_playback
        child.enqueueResponse([
            "status": "OK",
            "availability": "AVAILABLE",
            "occurrence_id": "occ-1",
            "occurrence_identity_state": "VERIFIED",
            "custody_state": "PRESERVED",
            "source_revision_id": "rev-1",
            "source_locator": "/isolated/source.mp4",
            "playback_identity_continuity": "NOT_ESTABLISHED",
        ])
        model.playPreview()
        await waitUntilIdle(model)
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "source_identity_playback")
        XCTAssertEqual(soughtTimes.count, 1)
        XCTAssertEqual(CMTimeCompare(soughtTimes[0], CMTime(value: 2000, timescale: 1000)), 0)
        XCTAssertTrue(model.ownsPlayer(for: .candidate(hybridCand.playbackOwnerID)))
        XCTAssertTrue(model.previewStatus.contains("PTS 2000"))

        // Eligible hybrid hit WITH candidate_ref also enables save & similarity
        let boundHybridJSON = Data(#"{"protocol_version":1,"request_id":"vip-h2","status":"OK","result":{"status":"HYBRID","lexical_state":"AVAILABLE","representation_kind":"POINT","candidates":[{"candidate_ref":"hybrid-ref-1","rank":1,"score":0.04,"point_key":"pk-2","has_dense_evidence":true,"has_lexical_evidence":true,"exact_term_matches":["arabesque"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":3000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":true,"location_kind":"POINT"}]}}"#.utf8)
        let boundEnv = try JSONDecoder().decode(BridgeEnvelope.self, from: boundHybridJSON)
        model.query = "arabesque"
        guard let sub = model.beginSearchSubmission() else { return XCTFail("Failed to begin search submission") }
        XCTAssertTrue(model.applySearchResponse(boundEnv, submission: sub, settings: model.startupSettings))
        let boundCand = try XCTUnwrap(model.candidates.first)
        model.selectedCandidate = boundCand
        model.selectedCollection = BridgeCollection(collection_id: "col-1", title: "Saved", created_at: "now", updated_at: "now")
        XCTAssertTrue(model.canSaveCurrentCandidate(boundCand))
    }

    @MainActor
    func testDensePointPlaybackSeeksVerifiedTimingAndFailsClosedOnUnmappedSegments() async throws {
        let child = StubBridgeChild()
        var soughtTimes: [CMTime] = []
        let segment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 10_000, timescale: 1000))
        )
        let model = DiscoveryModel(
            launcherArguments: [
                "--workspace-root", "/isolated/ws",
                "--manifest-path", "/isolated/manifest.json",
                "--index-root", "/isolated/index",
            ],
            bridge: PythonBridge(controller: child),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, target in
                soughtTimes.append(target)
                return true
            },
            loadPlaybackTrackSegments: { _ in [segment] }
        )

        let denseJSON = Data(#"{"candidate_ref":"dense-ref-1","rank":1,"score":0.9,"candidate_type":"POINT","evidence_class":"MATCHED","source_sample_pts":4500,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED"}"#.utf8)
        let cand = try JSONDecoder().decode(BridgeCandidate.self, from: denseJSON)
        model.selectedCandidate = cand

        child.enqueueResponse([
            "status": "OK",
            "availability": "AVAILABLE",
            "source_verification_state": "VERIFIED_AT_ADMISSION",
            "playback_identity_continuity": "NOT_ESTABLISHED",
            "source_locator": "/isolated/dense.mp4",
        ])
        model.playPreview()
        await waitUntilIdle(model)
        XCTAssertEqual(child.recordedRequests.last?["operation"] as? String, "source_playback")
        XCTAssertEqual(soughtTimes.count, 1)
        XCTAssertEqual(CMTimeCompare(soughtTimes[0], CMTime(value: 4500, timescale: 1000)), 0)
        XCTAssertTrue(model.previewStatus.contains("PTS 4500"))

        // Out-of-range PTS must fail closed without playing at t=0
        let outOfRangeJSON = Data(#"{"candidate_ref":"dense-ref-2","rank":1,"score":0.9,"candidate_type":"POINT","evidence_class":"MATCHED","source_sample_pts":99000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED"}"#.utf8)
        let outOfRangeRef = try JSONDecoder().decode(BridgeCandidate.self, from: outOfRangeJSON)
        model.selectedCandidate = outOfRangeRef
        child.enqueueResponse([
            "status": "OK",
            "availability": "AVAILABLE",
            "source_verification_state": "VERIFIED_AT_ADMISSION",
            "playback_identity_continuity": "NOT_ESTABLISHED",
            "source_locator": "/isolated/dense.mp4",
        ])
        model.playPreview()
        await waitUntilIdle(model)
        XCTAssertNil(model.player)
        XCTAssertTrue(model.previewStatus.localizedCaseInsensitiveContains("unavailable")
                      || model.previewStatus.localizedCaseInsensitiveContains("timing"))
    }

    func testBridgeResponseContractAcceptsCanonicalPythonResultOperationNames() throws {
        let validCases: [(BridgeOperation, String)] = [
            (.search_hybrid, #"{"protocol_version":1,"request_id":"r1","status":"OK","result":{"status":"HYBRID","operation":"query-point-hybrid","lexical_state":"AVAILABLE","representation_kind":"POINT","candidates":[]}}"#),
            (.search_video, #"{"protocol_version":1,"request_id":"r2","status":"OK","result":{"status":"OK","operation":"query-video","hits":[]}}"#),
            (.search_by_image, #"{"protocol_version":1,"request_id":"r3","status":"OK","result":{"status":"OK","operation":"search-by-image","hits":[]}}"#),
            (.search_personal_local, #"{"protocol_version":1,"request_id":"r4","status":"OK","result":{"status":"OK","operation":"personal-local-search","hits":[]}}"#),
        ]
        for (operation, raw) in validCases {
            let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: Data(raw.utf8))
            XCTAssertNoThrow(try BridgeResponseContract.validate(envelope, operation: operation), "Failed for \(operation.rawValue)")
        }
        let mismatched = try JSONDecoder().decode(
            RawBridgeTransportEnvelope.self,
            from: Data(#"{"protocol_version":1,"request_id":"r5","status":"OK","result":{"status":"HYBRID","operation":"query-video","candidates":[]}}"#.utf8)
        )
        XCTAssertThrowsError(try BridgeResponseContract.validate(mismatched, operation: .search_hybrid))
    }

    func testTemporalValidationAndNegativePTSPreservationAcrossBridgeDecoders() throws {
        // 1. BridgeVideoHit: reject non-positive / non-reduced timebases, end <= start, negative stream_index
        let wf = String(repeating: "a", count: 64)
        let sha = String(repeating: "b", count: 64)
        let invalidVideoPayloads: [String] = [
            #"{"rank":1,"score":0.9,"window_fingerprint":"\#(wf)","source_sha256":"\#(sha)","stream_index":0,"start_pts":0,"end_pts_exclusive":30,"timebase_num":0,"timebase_den":30,"evidence_class":"MATCHED"}"#,
            #"{"rank":1,"score":0.9,"window_fingerprint":"\#(wf)","source_sha256":"\#(sha)","stream_index":0,"start_pts":0,"end_pts_exclusive":30,"timebase_num":2,"timebase_den":60,"evidence_class":"MATCHED"}"#,
            #"{"rank":1,"score":0.9,"window_fingerprint":"\#(wf)","source_sha256":"\#(sha)","stream_index":0,"start_pts":30,"end_pts_exclusive":30,"timebase_num":1,"timebase_den":30,"evidence_class":"MATCHED"}"#,
            #"{"rank":1,"score":0.9,"window_fingerprint":"\#(wf)","source_sha256":"\#(sha)","stream_index":-1,"start_pts":0,"end_pts_exclusive":30,"timebase_num":1,"timebase_den":30,"evidence_class":"MATCHED"}"#,
        ]
        for json in invalidVideoPayloads {
            XCTAssertThrowsError(try JSONDecoder().decode(BridgeVideoHit.self, from: Data(json.utf8)), "Must reject: \(json)")
        }
        // Valid negative signed PTS with 1001/30000 (gcd == 1) must succeed.
        let validNegVideo = #"{"rank":1,"score":0.9,"window_fingerprint":"\#(wf)","source_sha256":"\#(sha)","stream_index":0,"start_pts":-500,"end_pts_exclusive":-100,"timebase_num":1001,"timebase_den":30000,"evidence_class":"MATCHED"}"#
        let decodedNegVideo = try JSONDecoder().decode(BridgeVideoHit.self, from: Data(validNegVideo.utf8))
        XCTAssertEqual(decodedNegVideo.start_pts, -500)
        XCTAssertEqual(decodedNegVideo.end_pts_exclusive, -100)

        // 2. BridgeCandidate: reject non-reduced / non-positive timebases, negative stream_index, invalid interval
        let invalidCandidates: [String] = [
            #"{"rank":1,"score":0.9,"evidence_class":"MATCHED","source_sample_pts":10,"source_timebase_num":2,"source_timebase_den":60,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED"}"#,
            #"{"rank":1,"score":0.9,"evidence_class":"MATCHED","source_sample_pts":10,"source_timebase_num":0,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED"}"#,
            #"{"rank":1,"score":0.9,"evidence_class":"MATCHED","source_sample_pts":10,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":-1,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED"}"#,
            #"{"rank":1,"score":0.9,"evidence_class":"MATCHED","interval_availability":"AVAILABLE","interval_start_pts":30,"interval_end_pts_exclusive":30,"interval_timebase_num":1,"interval_timebase_den":30}"#,
            #"{"rank":1,"score":0.9,"evidence_class":"MATCHED","interval_availability":"AVAILABLE","interval_start_pts":10,"interval_end_pts_exclusive":30,"interval_timebase_num":2,"interval_timebase_den":60}"#,
        ]
        for json in invalidCandidates {
            XCTAssertThrowsError(try JSONDecoder().decode(BridgeCandidate.self, from: Data(json.utf8)), "Must reject: \(json)")
        }
        let validNegCandidate = #"{"rank":1,"score":0.9,"evidence_class":"MATCHED","source_sample_pts":-1000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","interval_availability":"AVAILABLE","interval_start_pts":-2000,"interval_end_pts_exclusive":-500,"interval_timebase_num":1,"interval_timebase_den":1000}"#
        let decodedNegCand = try JSONDecoder().decode(BridgeCandidate.self, from: Data(validNegCandidate.utf8))
        XCTAssertTrue(decodedNegCand.hasVerifiedNativeSeekTiming)
        XCTAssertEqual(decodedNegCand.source_sample_pts, -1000)

        // Direct memberwise construction with non-reduced timebase must still report hasVerifiedNativeSeekTiming == false.
        let unreducedCand = BridgeCandidate(
            candidate_ref: nil, source_revision_ref: nil, source_occurrence_ref: nil,
            query: nil, rank: 1, score: 0.9, candidate_type: "POINT", evidence_class: "MATCHED",
            source_sample_pts: 10, source_timebase_num: 2, source_timebase_den: 60,
            selected_stream_index: 0, stream_attribution_state: "VERIFIED", occurrence_identity_state: "VERIFIED",
            source_availability: nil, preview_availability: nil, interval_availability: nil,
            interval_start_pts: nil, interval_end_pts_exclusive: nil, interval_timebase_num: nil,
            interval_timebase_den: nil, interval_provenance: nil, point_key: nil,
            has_dense_evidence: nil, has_lexical_evidence: nil, dense_score: nil,
            exact_term_matches: nil, source_revision_id: nil, occurrence_id: nil,
            binding_eligible: nil, location_kind: nil
        )
        XCTAssertFalse(unreducedCand.hasVerifiedNativeSeekTiming)

        // 3. ManagedLibraryReply.Hit: reject end <= start, non-reduced timebase, negative stream_index; preserve optional evidence_class and negative PTS
        let invalidLibraryHits: [String] = [
            #"{"occurrence_id":"occ-1","window_fingerprint":"\#(wf)","score":0.9,"stream_index":0,"start_pts":30,"end_pts_exclusive":30,"timebase_num":1,"timebase_den":30}"#,
            #"{"occurrence_id":"occ-1","window_fingerprint":"\#(wf)","score":0.9,"stream_index":0,"start_pts":0,"end_pts_exclusive":30,"timebase_num":2,"timebase_den":60}"#,
            #"{"occurrence_id":"occ-1","window_fingerprint":"\#(wf)","score":0.9,"stream_index":-1,"start_pts":0,"end_pts_exclusive":30,"timebase_num":1,"timebase_den":30}"#,
        ]
        for json in invalidLibraryHits {
            XCTAssertThrowsError(try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data(json.utf8)), "Must reject: \(json)")
        }
        let validNegHit = try JSONDecoder().decode(
            ManagedLibraryReply.Hit.self,
            from: Data(#"{"occurrence_id":"occ-1","window_fingerprint":"\#(wf)","score":0.9,"start_pts":-10,"end_pts_exclusive":0,"timebase_num":1,"timebase_den":30}"#.utf8)
        )
        XCTAssertNil(validNegHit.evidence_class)
        XCTAssertEqual(validNegHit.start_pts, -10)

        // 4. PersonalLibraryManagementView.validatePersonalHitSaveProvenance must refuse missing evidence_class (no silent "MATCHED" default)
        XCTAssertEqual(
            PersonalLibraryManagementView.validatePersonalHitSaveProvenance(
                query: "arabesque", hits: [validNegHit], hit: validNegHit
            ),
            .invalid(message: "Assertion evidence class is unavailable for saving this hit.")
        )
        let attributedHit = try JSONDecoder().decode(
            ManagedLibraryReply.Hit.self,
            from: Data(#"{"occurrence_id":"occ-1","window_fingerprint":"\#(wf)","score":0.9,"start_pts":-10,"end_pts_exclusive":0,"timebase_num":1,"timebase_den":30,"evidence_class":"VISUALLY_OBSERVED"}"#.utf8)
        )
        XCTAssertEqual(
            PersonalLibraryManagementView.validatePersonalHitSaveProvenance(
                query: " arabesque ", hits: [attributedHit], hit: attributedHit
            ),
            .valid(query: "arabesque", rank: 1, evidenceClass: "VISUALLY_OBSERVED")
        )
    }

    private func sampleSavedSelection(collectionID: String) -> BridgeSavedSelection {
        BridgeSavedSelection(
            selection_id: "pt-1", collection_id: collectionID, occurrence_id: "occ-1",
            revision_id: "rev-1", source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, pts: 10, timebase_num: 1, timebase_den: 30,
            generation_id: nil, semantic_space_id: nil, source_availability: nil,
            current_identity_state: nil, index_evidence_state: nil
        )
    }

    private func sampleLibraryHit() throws -> ManagedLibraryReply.Hit {
        try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"\(String(repeating: "a", count: 64))","score":0.92,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
    }

    private func decodeSavedWindowReference(selectionID: String, collectionID: String) throws -> BridgeSavedWindowReference {
        var dict = savedReference(queryText: "grand jete")
        dict["selection_id"] = selectionID
        dict["collection_id"] = collectionID
        let data = try JSONSerialization.data(withJSONObject: dict)
        return try JSONDecoder().decode(BridgeSavedWindowReference.self, from: data)
    }

    @MainActor
    func testCreatePersonalCollectionResetsPriorEvidenceAndUpdatesRenameTitle() async throws {
        let child = StubBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child)
        )
        let prior = BridgeCollection(collection_id: "col-old", title: "Old", created_at: "t0", updated_at: "t0")
        model.collections = [prior]
        model.selectedCollection = prior
        model.renameCollectionTitle = "Old"
        model.savedSelections = [sampleSavedSelection(collectionID: "col-old")]
        model.savedWindowReferences = [try decodeSavedWindowReference(selectionID: "sel-old", collectionID: "col-old")]
        model.collectionSeekStatus = ["sel-old": "Playback authorized"]

        child.enqueueResponse([
            "status": "OK",
            "collection": [
                "collection_id": "col-new", "title": "Fresh",
                "created_at": "2026-12-30T00:00:00Z", "updated_at": "2026-12-30T00:00:00Z",
            ],
        ])

        let created = try await model.createPersonalCollection(title: "Fresh")
        XCTAssertEqual(created.collection_id, "col-new")
        XCTAssertEqual(model.selectedCollection?.collection_id, "col-new")
        XCTAssertEqual(model.renameCollectionTitle, "Fresh")
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        XCTAssertTrue(model.collectionSeekStatus.isEmpty)
        XCTAssertEqual(model.collections.map(\.collection_id), ["col-old", "col-new"])
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.activeCollectionOperationID)
    }

    @MainActor
    func testSavePersonalHitWithNilSelectionAndFailedRefreshSetsCollectionWithoutStaleLeak() async throws {
        let child = StubBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child)
        )
        let target = BridgeCollection(collection_id: "col-1", title: "My Collection", created_at: "t0", updated_at: "t0")
        model.collections = [target]
        model.selectedCollection = nil
        model.savedSelections = [sampleSavedSelection(collectionID: "col-stale")]
        model.savedWindowReferences = [try decodeSavedWindowReference(selectionID: "sel-stale", collectionID: "col-stale")]
        model.collectionSeekStatus = ["sel-stale": "stale status"]

        let refDict = savedReference(queryText: "grand jete")
        child.enqueueResponse(["status": "OK", "reference": refDict])
        child.enqueueResponse(["status": "ERROR", "error_code": "LIST_FAILED"], envelopeStatus: "ERROR")

        let saved = try await model.savePersonalHitToCollection(
            collectionID: "col-1", libraryID: "lib-1", generationID: "gen-1",
            hit: try sampleLibraryHit(), query: "grand jete", rank: 2, evidenceClass: "MATCHED"
        )
        XCTAssertEqual(saved.collection_id, "col-1")
        XCTAssertEqual(model.selectedCollection?.collection_id, "col-1")
        XCTAssertEqual(model.selectedCollection?.title, "My Collection")
        XCTAssertEqual(model.renameCollectionTitle, "My Collection")
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.collectionSeekStatus.isEmpty)
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["sel-1"])
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.activeCollectionOperationID)
    }

    @MainActor
    func testCreatePersonalCollectionSerializesAgainstLoadAndOpenCollection() async throws {
        let child = StubBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child)
        )
        let existing = BridgeCollection(collection_id: "col-existing", title: "Existing", created_at: "t0", updated_at: "t0")
        model.collections = [existing]
        child.enqueueResponse([
            "status": "OK",
            "collection": [
                "collection_id": "col-serial", "title": "Serialized",
                "created_at": "2026-12-30T00:00:00Z", "updated_at": "2026-12-30T00:00:00Z",
            ],
        ])

        let gate = PersonalCollectionTestGate()
        model.collectionResponseBarrierForTesting = { await gate.block() }
        let createTask = Task { @MainActor in
            try await model.createPersonalCollection(title: "Serialized")
        }
        await gate.waitUntilBlocked()

        XCTAssertTrue(model.isWorking)
        XCTAssertNotNil(model.activeCollectionOperationID)
        model.loadCollections()
        model.openCollection(existing)
        XCTAssertEqual(child.recordedRequests.count, 1)

        do {
            _ = try await model.createPersonalCollection(title: "Concurrent")
            XCTFail("Concurrent createPersonalCollection must throw staleOperation")
        } catch BridgeError.staleOperation {}

        model.collectionResponseBarrierForTesting = nil
        await gate.release()
        let created = try await createTask.value
        XCTAssertEqual(created.collection_id, "col-serial")
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.activeCollectionOperationID)
    }

    @MainActor
    func testSavePersonalHitSerializesAgainstLoadAndOpenCollection() async throws {
        let child = StubBridgeChild()
        let model = DiscoveryModel(
            launcherArguments: ["--workspace-root", "/isolated/ws"],
            bridge: PythonBridge(controller: child)
        )
        let existing = BridgeCollection(collection_id: "col-1", title: "Saved", created_at: "t0", updated_at: "t0")
        model.collections = [existing]
        let refDict = savedReference(queryText: "grand jete")
        child.enqueueResponse(["status": "OK", "reference": refDict])
        child.enqueueResponse(["status": "OK", "references": [refDict]])

        let gate = PersonalCollectionTestGate()
        model.collectionResponseBarrierForTesting = { await gate.block() }
        let hit = try sampleLibraryHit()
        let saveTask = Task { @MainActor in
            try await model.savePersonalHitToCollection(
                collectionID: "col-1", libraryID: "lib-1", generationID: "gen-1",
                hit: hit, query: "grand jete", rank: 2, evidenceClass: "MATCHED"
            )
        }
        await gate.waitUntilBlocked()

        XCTAssertTrue(model.isWorking)
        XCTAssertNotNil(model.activeCollectionOperationID)
        model.loadCollections()
        model.openCollection(existing)
        XCTAssertEqual(child.recordedRequests.count, 1)

        model.collectionResponseBarrierForTesting = nil
        await gate.release()
        let saved = try await saveTask.value
        XCTAssertEqual(saved.collection_id, "col-1")
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["sel-1"])
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.activeCollectionOperationID)
    }
}
