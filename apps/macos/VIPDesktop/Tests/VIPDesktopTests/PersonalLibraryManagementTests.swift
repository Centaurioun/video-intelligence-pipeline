import AVFoundation
import XCTest
@testable import VIPDesktop

final class PersonalLibraryManagementTests: XCTestCase {
    func testBoundWorkspaceSelectsPersonalDesktopAndIgnoresParentOverrides() throws {
        let settings = BridgeStartupSettings(pythonPath: "/unused/python", projectRoot: "/unused/project")
        let workspace = "/qualification/Bound Workspace"
        let configuration = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ["VIP_WORKSPACE": "/legacy", "PYTHONPATH": "/legacy/src"],
            bundleWorkspace: workspace
        )
        XCTAssertEqual(configuration.executable, "/bin/sh")
        XCTAssertEqual(configuration.arguments, [workspace + "/runtime/current/launchers/vip-runtime.sh", "personal-desktop"])
        XCTAssertEqual(configuration.environment["VIP_WORKSPACE"], workspace)
        XCTAssertNil(configuration.environment["PYTHONPATH"])
    }

    func testBoundWorkspaceRejectsDevelopmentOverrideAndRelativeBinding() {
        var settings = BridgeStartupSettings(pythonPath: "/unused/python", projectRoot: "/unused/project")
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings,
            parentEnvironment: [:], bundleWorkspace: "relative"))
        settings.developmentRuntimeOverride = true
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings,
            parentEnvironment: [:], bundleWorkspace: "/qualification"))
    }

    func testRejectsMismatchedJobProgressAndDisablesUncertainRetry() throws {
        let data = Data(#"{"status":"OK","library_id":"a","state":"INTERRUPTED_UNCERTAIN","job_id":"j","completed":1,"total":2,"coverage":"PARTIAL","excluded":1,"availability":"AVAILABLE","can_index":true}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
        XCTAssertThrowsError(try reply.validateStatus(for: "b"))
        try reply.validateStatus(for: "a")
        XCTAssertFalse(reply.mayStart)
        XCTAssertFalse(reply.mayCancel)
        XCTAssertTrue(reply.summary.contains("1 excluded"))
        XCTAssertTrue(reply.summary.contains("interrupted"))
    }

    func testRejectsExcessProgress() throws {
        let data = Data(#"{"status":"OK","library_id":"a","state":"RUNNING","job_id":"j","completed":3,"total":2,"coverage":"UNPUBLISHED","availability":"OFFLINE"}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
        XCTAssertThrowsError(try reply.validateStatus(for: "a"))
    }

    func testFixtureBindingRequiresExplicitDevelopmentAndNoFallback() throws {
        let env = ["VIP_CP05_FIXTURE": "/private/tmp/vip-generated-test"]
        var settings = BridgeStartupSettings(pythonPath: "/test/python", projectRoot: "/test")
        settings.developmentRuntimeOverride = true
        let config = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: env)
        XCTAssertNil(config.environment["PYTHONPATH"])
        XCTAssertEqual(config.arguments, ["-I", "-B", "/test/tests/vip_fvs/integration/personal_library_fixture.py",
                                          "desktop", "/private/tmp/vip-generated-test"])
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings,
            parentEnvironment: ["VIP_CP05_FIXTURE": "/Users/example/Movies"]))
    }

    func testGeneratedSearchResponsePreservesNativePTS() throws {
        let data = Data(#"{"protocol_version":1,"request_id":"fixture","status":"OK","result":{"status":"OK","hits":[{"occurrence_id":"occ","window_fingerprint":"win","score":1.0000000238418578,"start_pts":0,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":30}]}}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryEnvelope.self, from: data).result
        XCTAssertEqual(reply?.hits?.first?.end_pts_exclusive, 2)
    }
}

extension PersonalLibraryManagementTests {
    func testPreparationHasNoWindowCountAndCanCancel() throws {
        let data = Data(#"{"status":"OK","library_id":"a","state":"PREPARING","job_id":"j","completed":0,"total":0,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
        try reply.validateStatus(for: "a")
        XCTAssertFalse(reply.mayStart)
        XCTAssertTrue(reply.mayCancel)
        XCTAssertNotNil(BridgeOperation(rawValue: "library_playback"))
    }

    func testPlaybackControllerMapsContiguousMultiSegmentSourceTimes() {
        let seg1 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 10, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let seg2 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 90, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 70, timescale: 30), duration: CMTime(value: 90, timescale: 30))
        )
        let mapped1 = PlaybackController.mapSourceOffsetToTarget(CMTime(value: 30, timescale: 30), segments: [seg1, seg2])
        XCTAssertEqual(mapped1, CMTime(value: 40, timescale: 30))
        let mapped2 = PlaybackController.mapSourceOffsetToTarget(CMTime(value: 75, timescale: 30), segments: [seg2, seg1])
        XCTAssertEqual(mapped2, CMTime(value: 85, timescale: 30))
        // Unmapped time beyond end fails closed
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(CMTime(value: 150, timescale: 30), segments: [seg1, seg2]))
    }

    func testPlaybackControllerFailsClosedOnGapsEmptyAndOverlappingSegments() {
        let seg1 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let gapped = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 61, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 61, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let overlapping = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 59, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 59, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let empty = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let probe = CMTime(value: 30, timescale: 30)
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: []))
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: [seg1, gapped]))
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: [seg1, overlapping]))
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: [seg1, empty]))
    }

    @MainActor
    func testPlaybackControllerRejectsStaleTokenAndTracksSingleOwner() {
        let controller = PlaybackController()
        let ownerA = PlaybackPresentationOwner.candidate("personal-library:lib-1:gen-1:hit-a")
        let ownerB = PlaybackPresentationOwner.candidate("personal-library:lib-1:gen-1:hit-b")

        let tokenA = controller.beginPlayback(owner: ownerA)
        XCTAssertTrue(controller.isCurrent(token: tokenA, owner: ownerA))

        let tokenB = controller.beginPlayback(owner: ownerB)
        XCTAssertGreaterThan(tokenB, tokenA)
        XCTAssertFalse(controller.isCurrent(token: tokenA, owner: ownerA))
        XCTAssertTrue(controller.isCurrent(token: tokenB, owner: ownerB))

        controller.invalidate()
        XCTAssertFalse(controller.isCurrent(token: tokenB, owner: ownerB))
        XCTAssertNil(controller.currentOwner)
    }

    func testPlaybackControllerStrictBindingEligibilityFailsClosed() {
        XCTAssertFalse(PlaybackController.isBindingEligible(nil))
        XCTAssertFalse(PlaybackController.isBindingEligible(false))
        XCTAssertTrue(PlaybackController.isBindingEligible(true))
    }

    func testPlaybackControllerAwaitReadyToPlayReturnsFalseWhenCancelled() async {
        let item = AVPlayerItem(url: URL(fileURLWithPath: "/nonexistent/vip-cancel-probe.mov"))
        let task = Task {
            await PlaybackController.awaitReadyToPlay(item)
        }
        try? await Task.sleep(for: .milliseconds(20))
        task.cancel()
        let ready = await task.value
        XCTAssertFalse(ready)
    }

    func testSavedCollectionReferenceFormattingAndErrorMapping() throws {
        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"fp-1","score":0.9,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
        let ref = formatSavedCollectionReference(library: "lib-1", generation: "gen-2", hit: hit)
        XCTAssertEqual(ref, "lib-1:gen-2:occ-1:fp-1:10-20@1/30")
        let fallbackRef = formatSavedCollectionReference(library: "lib-1", generation: nil, hit: hit)
        XCTAssertEqual(fallbackRef, "lib-1:unknown:occ-1:fp-1:10-20@1/30")
        XCTAssertEqual(
            personalLibraryErrorMessage(BridgeError.operationFailure("COLLECTION_UNAVAILABLE")),
            "Local operation failed (COLLECTION_UNAVAILABLE). Refresh the library and try again."
        )
    }

    @MainActor
    func testPersonalCollectionCreateAndSaveSetSanitizedErrorOnInvalidInput() async throws {
        let model = DiscoveryModel()
        do {
            _ = try await model.createPersonalCollection(title: "   ")
            XCTFail("Expected invalidArguments error")
        } catch {
            XCTAssertEqual(model.personalCollectionError, personalLibraryErrorMessage(BridgeError.invalidArguments))
        }

        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"fp-1","score":0.9,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
        do {
            _ = try await model.savePersonalHitToCollection(collectionID: "", libraryID: "lib-1", generationID: "g1", hit: hit)
            XCTFail("Expected invalidArguments error")
        } catch {
            XCTAssertEqual(model.personalCollectionError, personalLibraryErrorMessage(BridgeError.invalidArguments))
        }
    }
}
