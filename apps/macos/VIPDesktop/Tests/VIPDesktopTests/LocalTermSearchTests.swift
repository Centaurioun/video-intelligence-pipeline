import Foundation
import XCTest
@testable import VIPDesktop

final class LocalTermSearchTests: XCTestCase {
    func testModeSwitchDropsStaleResultsAndReturnState() {
        var state = PersonalDiscoveryState()
        state.selectLibrary("L")
        state.setQuery("piruet")
        let pending = state.beginSearch()
        XCTAssertFalse(state.expandTerms)
        state.setExpandTerms(true)
        XCTAssertFalse(state.accept(pending, generation: "old", hits: []))
        XCTAssertEqual(state.query, "piruet")
        var saved = DiscoveryReturn(query: "piruet", scope: ["L"], results: [],
                                    message: "Ready", expandTerms: true,
                                    catalogVersion: "ballet-ontology-v2-exploratory-1")
        XCTAssertFalse(saved.matches("piruet", ["L"]))
        XCTAssertTrue(saved.matches("piruet", ["L"], expandTerms: true))
        saved.catalogVersion = "retired-catalog"
        XCTAssertFalse(saved.matches("piruet", ["L"], expandTerms: true))
        saved.catalogVersion = nil
        XCTAssertFalse(saved.matches("piruet", ["L"], expandTerms: true))
    }

    func testRejectsUnrelatedOrMissingProvenance() throws {
        let direct = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(#"{"status":"OK"}"#.utf8))
        XCTAssertThrowsError(try direct.verifiedTerms(for: "piruet", requested: true))
        XCTAssertNil(try direct.verifiedTerms(for: "piruet", requested: false))
        let assisted = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
        {"status":"OK","query_assistance":{"catalog_version":"ballet-ontology-v2-exploratory-1","mode":"LOCAL_TERMS",
        "variants":[{"role":"original","text":"piruet"},{"role":"canonical_fr","text":"pirouette"}]}}
        """.utf8))
        XCTAssertThrowsError(try assisted.verifiedTerms(for: "other", requested: true))
        XCTAssertThrowsError(try assisted.verifiedTerms(for: "piruet", requested: false))
        let info = try XCTUnwrap(assisted.verifiedTerms(for: "piruet", requested: true))
        XCTAssertTrue(info.summary.contains("pirouette"))
        let stale = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
        {"status":"OK","query_assistance":{"catalog_version":"retired-catalog","mode":"DIRECT",
        "variants":[{"role":"original","text":"piruet"}]}}
        """.utf8))
        XCTAssertThrowsError(try stale.verifiedTerms(for: "piruet", requested: true))
    }
    func testLibraryRequestKeepsDirectModeAndRequiresRealBoolean() throws {
        let direct: [String: Any] = ["library_id": "l", "query": "piruet", "top_k": 10]
        func encoded(_ arguments: [String: Any]) throws -> Data {
            try BridgeRequestContract.encode(requestID: "synthetic", operation: "library_search",
                                             arguments: arguments)
        }
        XCTAssertFalse(String(decoding: try encoded(direct), as: UTF8.self).contains("expand_terms"))
        for value in [true, false] {
            let payload = try encoded(direct.merging(["expand_terms": value]) { _, new in new })
            XCTAssertTrue(String(decoding: payload, as: UTF8.self).contains("expand_terms"))
        }
        for invalid in [1, "true", 0, NSNull()] as [Any] {
            XCTAssertThrowsError(try encoded(direct.merging(["expand_terms": invalid]) { _, new in new }))
        }
        XCTAssertThrowsError(try encoded(["expand_terms": true, "query": "p", "top_k": 1]))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "synthetic",
            operation: "library_list", arguments: ["expand_terms": true]))
    }
}
