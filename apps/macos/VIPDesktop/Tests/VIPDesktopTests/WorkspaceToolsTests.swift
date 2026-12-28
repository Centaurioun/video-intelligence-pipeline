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

    func testProfileSummaryKeepsPlaybackSeparateAndNeverInfersDenial() {
        let profile = LocalMCPProfile(libraries: ["one"], frames: false, paths: false,
                                      playback_library_ids: ["two"])
        XCTAssertEqual(profile.summary(for: "one"), "Listed · Playback off")
        XCTAssertEqual(profile.summary(for: "two"), "Not explicitly listed · Playback configured")
        XCTAssertEqual(profile.summary(for: "other"), "Not explicitly listed · Playback off")
    }

    func testLocalProfileCannotReadRedirectedOrOversizedFiles() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: root) }
        let path = root.appendingPathComponent("settings.json")
        let valid = Data(#"{"libraries":[],"frames":false,"paths":false,"playback_library_ids":[]}"#.utf8)
        try valid.write(to: path)
        XCTAssertFalse(try LocalMCPProfile.read(in: root).paths)
        try (valid + Data(repeating: 32, count: 65536)).write(to: path)
        XCTAssertThrowsError(try LocalMCPProfile.read(in: root))
        let other = root.appendingPathComponent("other")
        try valid.write(to: other)
        try FileManager.default.removeItem(at: path)
        try FileManager.default.createSymbolicLink(at: path, withDestinationURL: other)
        XCTAssertThrowsError(try LocalMCPProfile.read(in: root))
    }
}
