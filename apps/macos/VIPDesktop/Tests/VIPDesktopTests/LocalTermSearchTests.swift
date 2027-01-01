import Foundation
import XCTest
@testable import VIPDesktop

final class LocalTermSearchTests: XCTestCase {
    private func reply(_ id: String, variant: String = "pirouette", profile: String = "profile") throws -> ManagedLibraryReply {
        try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
        {"status":"OK","library_id":"\(id)","generation":"g","compatibility_sha256":"\(profile)",
         "hits":[{"occurrence_id":"occ","window_fingerprint":"fp","score":0.4,"source_revision_id":"r",
                  "stream_index":0,"start_pts":0,"end_pts_exclusive":5,"timebase_num":1,"timebase_den":30}],
         "query_assistance":{"catalog_version":"ballet-ontology-v2-exploratory-1","mode":"LOCAL_TERMS",
          "variants":[{"role":"original","text":"piruet"},{"role":"canonical_fr","text":"\(variant)"}]}}
        """.utf8))
    }

    @MainActor
    private func twoFolders(_ second: () throws -> ManagedLibraryReply) async throws -> AllVideosBatch {
        let first = try reply("one")
        return try await AllVideosBatch.collect(
            [(.init(library_id: "one", name: "One"), nil), (.init(library_id: "two", name: "Two"), nil)],
            text: "piruet", expandTerms: true
        ) { item, _ in
            if item.library_id == "one" { return first }
            return try second()
        }
    }

    @MainActor
    func testAssistedSearchNeverReturnsAnEarlierHitOnClientOrIdentityFailure() async throws {
        let failures: [BridgeError] = [.operationFailure("MODEL_WARMING"), .operationFailure("QUERY_VECTOR_INVALID"),
                                       .transportUncertain("pipe_read_timeout"), .operationFailure("LIBRARY_SCOPE_DENIED")]
        for error in failures {
            do {
                _ = try await twoFolders { throw error }
                XCTFail("Client failure was converted to partial success")
            } catch let received as BridgeError {
                XCTAssertEqual(received.localizedDescription, error.localizedDescription)
            }
        }
        for invalid in [try reply("two", variant: "other"), try reply("wrong"), try reply("two", profile: "different")] {
            do {
                _ = try await twoFolders { invalid }
                XCTFail("Inconsistent search provenance was accepted")
            } catch BridgeError.invalidPayload {}
        }
    }

    @MainActor
    func testAssistedSearchRetainsHealthySiblingOnlyForKnownPublicationFailures() async throws {
        for code in ["LIBRARY_INDEX_VERIFICATION_FAILED", "LIBRARY_NOT_INDEXED", "LIBRARY_GENERATION_INVALID"] {
            let batch = try await twoFolders { throw BridgeError.operationFailure(code) }
            XCTAssertEqual(batch.found.map { $0.library.id }, ["one"])
            XCTAssertEqual(batch.missing, 1)
        }
        do {
            _ = try await AllVideosBatch.collect([(.init(library_id: "one", name: "One"), nil)],
                                                  text: "piruet", expandTerms: true) { _, _ in
                throw BridgeError.operationFailure("LIBRARY_NOT_INDEXED")
            }
            XCTFail("No verified folder cannot constitute a successful search")
        } catch BridgeError.operationFailure("LIBRARY_NOT_INDEXED") {}
    }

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

extension LocalTermSearchTests {
    @MainActor
    func testDirectSearchDistinguishesBlockedModelFromZeroMatches() async throws {
        let one = ManagedLibraryReply.Item(library_id: "one", name: "One")
        let two = ManagedLibraryReply.Item(library_id: "two", name: "Two")
        let denial = BridgeError.operationFailure("OWNER_ACCESS_DENIED")
        do {
            _ = try await AllVideosBatch.collect([(one, nil)], text: "dance", expandTerms: false) { _, _ in
                throw denial
            }
            XCTFail("No folder answered the search")
        } catch BridgeError.operationFailure("OWNER_ACCESS_DENIED") {}
        XCTAssertTrue(personalLibraryErrorMessage(denial).contains("model service"))
        let empty = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
        {"status":"OK","library_id":"two","generation":"g","coverage":"PARTIAL","hits":[]}
        """.utf8))
        let batch = try await AllVideosBatch.collect([(one, nil), (two, nil)], text: "dance", expandTerms: false) { item, _ in
            if item.id == one.id { throw denial }
            return empty
        }
        XCTAssertTrue(batch.found.isEmpty)
        XCTAssertEqual(batch.missing, 2)
    }
}
