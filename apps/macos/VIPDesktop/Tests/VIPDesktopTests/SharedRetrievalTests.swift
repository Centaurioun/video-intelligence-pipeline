import XCTest
@testable import VIPDesktop

@MainActor
final class SharedRetrievalTests: XCTestCase {
    func testDiscoveryModelStartupSettingsPreserveCompleteTrustContext() {
        let model = DiscoveryModel()
        model.pythonPath = "/usr/bin/python3"
        model.projectRoot = "/tmp/project"
        model.manifestPath = "/tmp/manifest.json"
        model.indexRoot = "/tmp/index"
        model.modelProfilePath = "/tmp/profile.json"
        model.sourceManifestPaths = ["/tmp/source_a.json", "/tmp/source_b.json"]
        model.expectedAttestationSHA256 = "abc123"
        model.allowedInventoryRoot = "/tmp/inventory"
        model.attributeVerifiedOccurrences = true
        model.hybridConfigPath = "/tmp/hybrid.json"
        model.videoConfigPath = "/tmp/video.json"

        let settings = model.startupSettings
        XCTAssertEqual(settings.sourceManifestPaths, ["/tmp/source_a.json", "/tmp/source_b.json"])
        XCTAssertEqual(settings.expectedAttestationSHA256, "abc123")
        XCTAssertEqual(settings.allowedInventoryRoot, "/tmp/inventory")
        XCTAssertTrue(settings.attributeVerifiedOccurrences)
        XCTAssertEqual(settings.hybridConfigPath, "/tmp/hybrid.json")
        XCTAssertEqual(settings.videoConfigPath, "/tmp/video.json")
    }

    func testModeChangeAndFailedSearchClearIncompatibleResultMetadata() throws {
        let model = DiscoveryModel()
        let hybridJSON = #"{"protocol_version":1,"request_id":"vip-h1","status":"OK","result":{"status":"HYBRID","lexical_state":"AVAILABLE","representation_kind":"POINT","terminology":{"lookup_key":"arabesque","canonical_terms":["arabesque"],"status":"CANONICAL"},"candidates":[{"rank":1,"score":0.032,"point_key":"pk-1","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["arabesque"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}]}}"#.data(using: .utf8)!
        let env = try JSONDecoder().decode(BridgeEnvelope.self, from: hybridJSON)

        model.retrievalMode = .hybrid
        model.applySearchResponse(env, forMode: .hybrid, settings: model.startupSettings)
        XCTAssertEqual(model.candidates.count, 1)
        XCTAssertEqual(model.hybridLexicalState, "AVAILABLE")
        XCTAssertEqual(model.hybridTerminology?.status, "CANONICAL")
        XCTAssertEqual(model.activeRepresentationKind, "POINT")

        // Changing mode must clear incompatible results & terminology
        model.retrievalMode = .video
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertTrue(model.videoHits.isEmpty)
        XCTAssertNil(model.hybridTerminology)
        XCTAssertNil(model.hybridLexicalState)
        XCTAssertEqual(model.activeRepresentationKind, "VIDEO_WINDOW")

        // Re-populate hybrid, then fail search: must clear obsolete terminology & candidates
        model.retrievalMode = .hybrid
        model.applySearchResponse(env, forMode: .hybrid, settings: model.startupSettings)
        XCTAssertEqual(model.candidates.count, 1)
        model.applySearchFailure(message: "HYBRID_UNAVAILABLE", forMode: .hybrid)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertTrue(model.videoHits.isEmpty)
        XCTAssertNil(model.hybridTerminology)
        XCTAssertNil(model.hybridLexicalState)
        XCTAssertEqual(model.status, "HYBRID_UNAVAILABLE")

        // Stale response for an old mode must be ignored
        model.retrievalMode = .dense
        model.applySearchResponse(env, forMode: .hybrid, settings: model.startupSettings)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertNil(model.hybridTerminology)
    }

    func testRealEG2StartupConfigurationOmitsFakeEmbedder() {
        let settings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            realEG2ModelRoot: "/tmp/eg2_model",
            realEG2ReceiptPath: "/tmp/eg2_receipt.json",
            expectedRealEG2ReceiptSHA256: String(repeating: "a", count: 64)
        )
        let config = makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:])
        XCTAssertFalse(config.arguments.contains("--fake-embedder"))
        XCTAssertTrue(config.arguments.contains("--real-eg2-model-root"))
        XCTAssertTrue(config.arguments.contains("--real-eg2-receipt-json"))
        XCTAssertTrue(config.arguments.contains("--expected-real-eg2-receipt-sha256"))
    }

    func testHybridAbstainAndNoMatchArePreservedAsCompletedEmptyOutcomes() throws {
        let model = DiscoveryModel()
        model.retrievalMode = .hybrid
        let abstainJSON = #"{"protocol_version":1,"request_id":"vip-h-abs","status":"NO_MATCH","result":{"status":"ABSTAIN","lexical_state":"AVAILABLE","representation_kind":"POINT","terminology":{"lookup_key":"pirouette","canonical_terms":["pirouette"],"status":"CANONICAL"},"candidates":[]}}"#.data(using: .utf8)!
        let env = try JSONDecoder().decode(BridgeEnvelope.self, from: abstainJSON)

        model.applySearchResponse(env, forMode: .hybrid, settings: model.startupSettings)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertEqual(model.hybridLexicalState, "AVAILABLE")
        XCTAssertEqual(model.hybridTerminology?.status, "CANONICAL")
        XCTAssertTrue(model.status.contains("abstained"))
    }

    func testPersonalLocalStartupSettingsTransitionABAChangesContextIdentity() {
        let model = DiscoveryModel()
        let ctxA1 = model.discoveryOperationContextID
        model.personalLocalLibraryModelRevision = "rev-1"
        let ctxB = model.discoveryOperationContextID
        XCTAssertNotEqual(ctxA1, ctxB)
        model.personalLocalLibraryModelRevision = ""
        let ctxA2 = model.discoveryOperationContextID
        XCTAssertNotEqual(ctxB, ctxA2)
        XCTAssertNotEqual(ctxA1, ctxA2, "A->B->A transition must produce a fresh startupContextID")
    }

    func testPresentationInvalidationDoesNotPoisonHealthyBridgeTransport() throws {
        final class LiveStubSession: BridgeChildSession, @unchecked Sendable {
            let generationID: BridgeGenerationID
            let configuration: BridgeLaunchConfiguration
            private let lock = NSLock()
            private var running = true
            var terminateCount = 0
            init(generationID: BridgeGenerationID, configuration: BridgeLaunchConfiguration) {
                self.generationID = generationID
                self.configuration = configuration
            }
            var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
            var processIdentifier: Int32? { 7777 }
            func writeAll(_ data: Data) throws {}
            func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk { .eof }
            func interruptIO() {}
            func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome {
                lock.lock(); running = false; terminateCount += 1; lock.unlock()
                return .retired(exitStatus: 0, reason: 1)
            }
            func closeHandlesAfterUnwind() {}
        }
        final class LiveStubFactory: BridgeSessionFactory, @unchecked Sendable {
            var session: LiveStubSession?
            func launch(generationID: BridgeGenerationID, configuration: BridgeLaunchConfiguration, onExit: @escaping BridgeExitObserver) throws -> any BridgeChildSession {
                let s = LiveStubSession(generationID: generationID, configuration: configuration)
                session = s
                return s
            }
        }

        let factory = LiveStubFactory()
        let bridge = PythonBridge(sessionFactory: factory)
        try bridge.start(configuration: BridgeLaunchConfiguration(executable: "/usr/bin/python3", arguments: [], environment: [:]))

        do {
            let model = DiscoveryModel(bridge: bridge)
            model.retrievalMode = .hybrid
            model.handleRetrievalModeChange()
            model.handleStartupSettingsChange()
            // Presentation invalidation must NOT kill the live bridge transport!
            XCTAssertTrue(bridge.isCurrentProcessRunning)
            XCTAssertEqual(factory.session?.terminateCount, 0)
        }
        // After DiscoveryModel deinit, lifecycle-owned shutdown retires the bridge cleanly.
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(factory.session?.terminateCount, 1)
    }
}
