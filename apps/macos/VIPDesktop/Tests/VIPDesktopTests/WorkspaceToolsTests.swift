import XCTest
@testable import VIPDesktop

final class WorkspaceToolsTests: XCTestCase {
    func testHoverUsesOnlyLoadedWindowsAndClampsEdges() {
        XCTAssertNil(LoadedWindow.index(x: 10, width: 0, count: 4))
        XCTAssertNil(LoadedWindow.index(x: .nan, width: 50, count: 2))
        XCTAssertNil(LoadedWindow.index(x: 1, width: 20, count: 0))
        XCTAssertEqual(LoadedWindow.index(x: -2, width: 100, count: 3), 0)
        XCTAssertEqual(LoadedWindow.index(x: 50, width: 100, count: 3), 1)
        XCTAssertEqual(LoadedWindow.index(x: 100, width: 100, count: 3), 2)
    }

    func testLocalPolicyRejectsMalformedAndMissingPermissions() throws {
        let policy = try JSONDecoder().decode(LocalMCPProfile.self, from: Data(
            #"{"libraries":["a","b"],"paths":false,"frames":true,"playback_library_ids":["a"]}"#.utf8))
        XCTAssertTrue(policy.frames)
        XCTAssertFalse(policy.paths)
        XCTAssertEqual(policy.playback_library_ids, ["a"])
        XCTAssertThrowsError(try JSONDecoder().decode(LocalMCPProfile.self, from: Data("{}".utf8)))
        XCTAssertThrowsError(try JSONDecoder().decode(LocalMCPProfile.self, from: Data(
            #"{"libraries":[],"paths":"yes","frames":true,"playback_library_ids":[]}"#.utf8)))
    }
}
