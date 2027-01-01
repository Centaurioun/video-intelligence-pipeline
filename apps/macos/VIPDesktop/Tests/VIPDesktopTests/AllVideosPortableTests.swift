import XCTest
@testable import VIPDesktop

final class AllVideosPortableTests: XCTestCase {
    func testAllVideosCountsUseSingularOnlyForOne() {
        XCTAssertEqual(AllVideosView.countText(moments: 1, folders: 1), "1 moment across 1 folder")
        XCTAssertEqual(AllVideosView.countText(moments: 0, folders: 2), "0 moments across 2 folders")
        XCTAssertEqual(AllVideosView.countText(moments: nil, folders: 1), "Search across 1 folder")
    }

    func testSampleRetainsPortableRoutingAndIdentity() throws {
        let hit = ManagedLibraryReply.Hit(
            occurrence_id: "occ", window_fingerprint: "old", score: 0.8,
            stream_index: 0, start_pts: 0, end_pts_exclusive: 10,
            timebase_num: 1, timebase_den: 30, source_revision_id: "rev")
        let sample = try JSONDecoder().decode(ManagedLibraryReply.SourceSample.self, from: Data("""
        {"window_fingerprint":"new","expected_ordinal":1,"stream_index":0,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
        let workspace = URL(fileURLWithPath: "/tmp/portable")
        let match = AllVideosMatch(library: .init(library_id: "lib", name: "Library"),
                                   generation: "gen", hit: hit, workspace: workspace)
        let selected = match.sample(sample)
        XCTAssertEqual(selected.workspace, workspace)
        XCTAssertEqual(selected.generation, "gen")
        XCTAssertEqual(selected.hit.source_revision_id, "rev")
        XCTAssertEqual(selected.hit.window_fingerprint, "new")
    }
}

final class DiscoveryReturnTests: XCTestCase {
    func testOnlyRestoreSameQueryAndLibraryRevision() {
        let saved = DiscoveryReturn(query: "dance", scope: ["a", "1"], results: [], message: "0 moments")
        XCTAssertTrue(saved.matches("dance", ["a", "1"]))
        XCTAssertFalse(saved.matches("turn", ["a", "1"]))
        XCTAssertFalse(saved.matches("dance", ["b", "1"]))
        XCTAssertFalse(saved.matches("dance", ["a", "2"]))
    }
}

extension AllVideosPortableTests {
    func testSaveAfterInspectingSingleMatchPreservesDisplayedSearchRank() {
        func match(_ library: String, _ score: Double) -> AllVideosMatch {
            let hit = ManagedLibraryReply.Hit(
                occurrence_id: library, window_fingerprint: "window", score: score,
                start_pts: 1, end_pts_exclusive: 2, timebase_num: 1, timebase_den: 30,
                evidence_class: "MATCHED")
            return AllVideosMatch(library: .init(library_id: library, name: library),
                                  generation: "gen", hit: hit)
        }
        let original = match("first", 0.4)
        let ranked = AllVideosMatch.ranked([original, match("second", 0.9)])
        let inspected = ranked[1].hit
        XCTAssertEqual(PersonalLibraryManagementView.validatePersonalHitSaveProvenance(
            query: "dance", hits: [inspected], hit: inspected),
            .valid(query: "dance", rank: 2, evidenceClass: "MATCHED"))
        XCTAssertEqual(PersonalLibraryManagementView.validatePersonalHitSaveProvenance(
            query: "dance", hits: [original.hit], hit: original.hit),
            .valid(query: "dance", rank: 1, evidenceClass: "MATCHED"))
    }
}
