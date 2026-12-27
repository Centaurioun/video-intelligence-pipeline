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

    func testNoMatchAndHybridAbstainRemainCompletedEmptyOutcomes() throws {
        let model = DiscoveryModel()
        let noMatchJSON = #"{"protocol_version":1,"request_id":"vip-nm","status":"NO_MATCH","result":{"status":"NO_MATCH","candidates":[]}}"#.data(using: .utf8)!
        let noMatch = try JSONDecoder().decode(BridgeEnvelope.self, from: noMatchJSON)
        model.retrievalMode = .dense
        model.applySearchResponse(noMatch, forMode: .dense, settings: model.startupSettings)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertTrue(model.status.hasPrefix("0 results"))

        let abstainJSON = #"{"protocol_version":1,"request_id":"vip-ab","status":"NO_MATCH","result":{"status":"ABSTAIN","lexical_state":"UNAVAILABLE","representation_kind":"POINT","terminology":{"lookup_key":"arabesque","canonical_terms":[],"status":"NOT_OBSERVED"},"candidates":[]}}"#.data(using: .utf8)!
        let abstain = try JSONDecoder().decode(BridgeEnvelope.self, from: abstainJSON)
        model.retrievalMode = .hybrid
        model.applySearchResponse(abstain, forMode: .hybrid, settings: model.startupSettings)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertEqual(model.hybridLexicalState, "UNAVAILABLE")
        XCTAssertEqual(model.hybridTerminology?.lookup_key, "arabesque")
        XCTAssertTrue(model.status.hasPrefix("0 results"))
    }

    func testRealEG2StartupConfigurationOmitsFakeEmbedder() throws {
        let settings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            realEG2ModelRoot: "/tmp/eg2_model",
            realEG2ReceiptPath: "/tmp/eg2_receipt.json",
            expectedRealEG2ReceiptSHA256: String(repeating: "a", count: 64)
        )
        let config = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ["VIP_WORKSPACE": "/isolated/workspace"]
        )
        XCTAssertFalse(config.arguments.contains("--fake-embedder"))
        XCTAssertTrue(config.arguments.contains("--real-eg2-model-root"))
        XCTAssertTrue(config.arguments.contains("--real-eg2-receipt-json"))
        XCTAssertTrue(config.arguments.contains("--expected-real-eg2-receipt-sha256"))
    }
}
