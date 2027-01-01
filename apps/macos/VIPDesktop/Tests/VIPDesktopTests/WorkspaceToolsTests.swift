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

    func testCardInitialPageSizeRemainsOneWhileOtherDisplaysLoadThirtyTwo() {
        XCTAssertEqual(PersonalSourceSamplePaging.initialPageSize(for: .cards), 1)
        XCTAssertEqual(PersonalSourceSamplePaging.initialPageSize(for: .list), 32)
        XCTAssertEqual(PersonalSourceSamplePaging.initialPageSize(for: .filmstrip), 32)
        XCTAssertEqual(PersonalSourceSamplePaging.initialPageSize(for: .contactSheet), 32)
    }

    func testCardHoverScrubFetchLimitBoundsAtEightWindows() {
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 0, totalCount: 0))
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 1, totalCount: 0))
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 1, totalCount: 1))
        XCTAssertEqual(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 1, totalCount: 5), 4)
        XCTAssertEqual(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 1, totalCount: 24), 7)
        XCTAssertEqual(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 0, totalCount: 24), 8)
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 5, totalCount: 5))
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 8, totalCount: 24))
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 12, totalCount: 24))
        XCTAssertNil(PersonalSourceSamplePaging.cardScrubFetchLimit(loadedCount: 1, totalCount: -2))
    }

    func testCardScrubTooltipGatesOnMultipleWindows() {
        XCTAssertEqual(PersonalSourceSamplePaging.cardScrubTooltip(totalCount: 0), "")
        XCTAssertEqual(PersonalSourceSamplePaging.cardScrubTooltip(totalCount: 1), "")
        XCTAssertEqual(
            PersonalSourceSamplePaging.cardScrubTooltip(totalCount: 2),
            "Move across the card to preview loaded windows"
        )
        XCTAssertEqual(
            PersonalSourceSamplePaging.cardScrubTooltip(totalCount: 24),
            "Move across the card to preview loaded windows"
        )
    }

    func testHoverTransitionsAcrossLoadedScrubWindows() {
        XCTAssertEqual(LoadedWindow.index(x: 0, width: 160, count: 1), 0)
        XCTAssertEqual(LoadedWindow.index(x: 159, width: 160, count: 1), 0)

        XCTAssertEqual(LoadedWindow.index(x: 0, width: 160, count: 5), 0)
        XCTAssertEqual(LoadedWindow.index(x: 40, width: 160, count: 5), 1)
        XCTAssertEqual(LoadedWindow.index(x: 80, width: 160, count: 5), 2)
        XCTAssertEqual(LoadedWindow.index(x: 120, width: 160, count: 5), 3)
        XCTAssertEqual(LoadedWindow.index(x: 159, width: 160, count: 5), 4)

        XCTAssertEqual(LoadedWindow.index(x: 10, width: 160, count: 8), 0)
        XCTAssertEqual(LoadedWindow.index(x: 30, width: 160, count: 8), 1)
        XCTAssertEqual(LoadedWindow.index(x: 50, width: 160, count: 8), 2)
        XCTAssertEqual(LoadedWindow.index(x: 70, width: 160, count: 8), 3)
        XCTAssertEqual(LoadedWindow.index(x: 90, width: 160, count: 8), 4)
        XCTAssertEqual(LoadedWindow.index(x: 110, width: 160, count: 8), 5)
        XCTAssertEqual(LoadedWindow.index(x: 130, width: 160, count: 8), 6)
        XCTAssertEqual(LoadedWindow.index(x: 150, width: 160, count: 8), 7)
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
