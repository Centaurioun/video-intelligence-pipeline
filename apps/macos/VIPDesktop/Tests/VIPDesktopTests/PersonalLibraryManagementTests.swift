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

    func testPlaybackControllerMapsFFmpegPresentationTimeThroughAVFoundationTargetTimeline() {
        let editListSegment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 1024, timescale: 12_288),
                                duration: CMTime(value: 61_440, timescale: 12_288)),
            target: CMTimeRange(start: .zero,
                                duration: CMTime(value: 61_440, timescale: 12_288))
        )

        let target = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 0, timescale: 12_288), segments: [editListSegment]
        )

        XCTAssertEqual(target, CMTime.zero)
    }

    func testPlaybackControllerMapsNonzeroStreamOriginAfterLeadingEmptyEditListSegment() {
        let emptyEditList = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: .zero, duration: .zero),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 5, timescale: 1))
        )
        let media = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 4, timescale: 1)),
            target: CMTimeRange(start: CMTime(value: 5, timescale: 1), duration: CMTime(value: 4, timescale: 1))
        )

        let valid = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 5, timescale: 1), segments: [emptyEditList, media]
        )
        let empty = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 4, timescale: 1), segments: [emptyEditList, media]
        )

        XCTAssertEqual(CMTimeCompare(valid ?? .invalid, CMTime(value: 5, timescale: 1)), 0)
        XCTAssertNil(empty)
    }

    func testPlaybackControllerMapsObservedEditListFixtureFromFFmpegPTS() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIP_RC03_EDIT_LIST_FIXTURE_PATH"] else {
            throw XCTSkip("Generated edit-list fixture was not supplied for this qualification run.")
        }
        let asset = AVURLAsset(url: URL(fileURLWithPath: path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let segments = try await track.load(.segments)
        let ffmpegPTS = CMTime(value: 0, timescale: 12_288)

        let target = PlaybackController.mapPresentationTimeToTarget(ffmpegPTS, trackSegments: segments)
        XCTAssertNotNil(target)
        XCTAssertEqual(CMTimeCompare(target!, .zero), 0)
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(ffmpegPTS, trackSegments: segments))
    }

    func testPlaybackControllerCorrelatesDistinguishableGeneratedFramesWithNonzeroStreamOrigin() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIP_RC03_NONZERO_STREAM_FIXTURE_PATH"] else {
            throw XCTSkip("Generated nonzero-origin fixture was not supplied for this qualification run.")
        }
        let asset = AVURLAsset(url: URL(fileURLWithPath: path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let segments = try await track.load(.segments)
        let reader = try AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
        ])
        reader.add(output)
        XCTAssertTrue(reader.startReading())

        let expected: [(Int64, String)] = [
            (81_920, "red"),
            (98_304, "green"),
            (114_688, "blue"),
            (131_072, "yellow"),
        ]
        var observed: [Int64: (UInt8, UInt8, UInt8)] = [:]
        while let sample = output.copyNextSampleBuffer() {
            let pts = CMSampleBufferGetPresentationTimeStamp(sample)
            guard let match = expected.first(where: { CMTimeCompare(CMTime(value: $0.0, timescale: 16_384), pts) == 0 }),
                  let pixel = CMSampleBufferGetImageBuffer(sample) else { continue }
            CVPixelBufferLockBaseAddress(pixel, .readOnly)
            let bytes = CVPixelBufferGetBaseAddress(pixel)!.assumingMemoryBound(to: UInt8.self)
            let stride = CVPixelBufferGetBytesPerRow(pixel)
            let x = CVPixelBufferGetWidth(pixel) / 2, y = CVPixelBufferGetHeight(pixel) / 2
            let address = bytes + y * stride + x * 4
            observed[match.0] = (address[0], address[1], address[2])
            CVPixelBufferUnlockBaseAddress(pixel, .readOnly)
        }
        XCTAssertEqual(reader.status, .completed)
        for (pts, colorName) in expected {
            let presentation = CMTime(value: pts, timescale: 16_384)
            let target = PlaybackController.mapPresentationTimeToTarget(presentation, trackSegments: segments)
            XCTAssertNotNil(target)
            XCTAssertEqual(CMTimeCompare(target!, presentation), 0)
            let color = try XCTUnwrap(observed[pts])
            switch colorName {
            case "red": XCTAssertTrue(color.0 < 40 && color.1 < 40 && color.2 > 200, "Unexpected red frame: \(color)")
            case "green": XCTAssertTrue(color.0 < 40 && color.1 > 90 && color.2 < 40, "Unexpected green frame: \(color)")
            case "blue": XCTAssertTrue(color.0 > 200 && color.1 < 40 && color.2 < 40, "Unexpected blue frame: \(color)")
            case "yellow": XCTAssertTrue(color.0 < 40 && color.1 > 200 && color.2 > 200, "Unexpected yellow frame: \(color)")
            default: XCTFail("Unknown expected color \(colorName)")
            }
        }
    }

    func testPlaybackControllerSeeksObservedVFRPresentationTimestamps() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIP_RC03_VFR_FIXTURE_PATH"] else {
            throw XCTSkip("Generated VFR fixture was not supplied for this qualification run.")
        }
        let asset = AVURLAsset(url: URL(fileURLWithPath: path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let segments = try await track.load(.segments)
        let reader = try AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
        ])
        reader.add(output)
        XCTAssertTrue(reader.startReading())

        var presentationTimes: [CMTime] = []
        while let sample = output.copyNextSampleBuffer() {
            guard CMSampleBufferGetImageBuffer(sample) != nil else { continue }
            presentationTimes.append(CMSampleBufferGetPresentationTimeStamp(sample))
        }
        XCTAssertEqual(reader.status, .completed)
        presentationTimes = presentationTimes
            .filter { $0.isValid && $0.isNumeric && !$0.isIndefinite }
            .sorted { CMTimeCompare($0, $1) < 0 }
        XCTAssertGreaterThanOrEqual(presentationTimes.count, 5)
        let intervals = zip(presentationTimes, presentationTimes.dropFirst()).map {
            CMTimeSubtract($1, $0)
        }
        XCTAssertGreaterThan(Set(intervals.map { CMTimeConvertScale($0, timescale: 1_000_000, method: .roundHalfAwayFromZero).value }).count, 1,
                             "The fixture must exercise variable presentation intervals, not nominal-FPS arithmetic.")

        let item = AVPlayerItem(asset: asset)
        let player = AVPlayer(playerItem: item)
        defer { player.pause() }
        let ready = await PlaybackController.awaitReadyToPlay(item)
        XCTAssertTrue(ready)
        for presentationTime in presentationTimes {
            let target = try XCTUnwrap(PlaybackController.mapPresentationTimeToTarget(
                presentationTime, trackSegments: segments
            ), "Cannot map VFR PTS \(presentationTime) through \(segments.map { String(describing: $0.timeMapping) }).")
            XCTAssertEqual(CMTimeCompare(target, presentationTime), 0)
            let sought = await PlaybackController.seekWhenReady(player: player, to: target)
            XCTAssertTrue(sought, "AVPlayer must complete an exact-tolerance seek at each observed source-native presentation PTS.")
            XCTAssertEqual(CMTimeCompare(player.currentTime(), target), 0,
                           "AVPlayer must land on the requested source-native presentation PTS.")
        }
    }

    func testPlaybackControllerMapsNonzeroPresentationTimeAcrossContiguousTargetSegments() {
        let first = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 1024, timescale: 1000),
                                duration: CMTime(value: 2000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 2, timescale: 1))
        )
        let second = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 3024, timescale: 1000),
                                duration: CMTime(value: 3000, timescale: 1000)),
            target: CMTimeRange(start: CMTime(value: 2, timescale: 1), duration: CMTime(value: 3, timescale: 1))
        )

        let mapped = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 3500, timescale: 1000), segments: [second, first]
        )
        XCTAssertNotNil(mapped)
        XCTAssertEqual(CMTimeCompare(mapped!, CMTime(value: 7, timescale: 2)), 0)
    }

    func testPlaybackControllerFailsClosedForPresentationGapsOverlapsAndWarpedSegments() {
        func segment(_ sourceStart: Int64, _ targetStart: Int64, _ duration: Int64,
                     targetDuration: Int64? = nil) -> PlaybackSegmentMapping {
            PlaybackSegmentMapping(
                isEmpty: false,
                source: CMTimeRange(start: CMTime(value: sourceStart, timescale: 1000),
                                    duration: CMTime(value: duration, timescale: 1000)),
                target: CMTimeRange(start: CMTime(value: targetStart, timescale: 1000),
                                    duration: CMTime(value: targetDuration ?? duration, timescale: 1000))
            )
        }

        XCTAssertNil(PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 1500, timescale: 1000), segments: [segment(1000, 0, 1000), segment(2000, 1100, 1000)]
        ))
        XCTAssertNil(PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 1500, timescale: 1000), segments: [segment(1000, 0, 1000), segment(2000, 900, 1000)]
        ))
        XCTAssertNil(PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 1000, targetDuration: 900)]
        ))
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

    func testLibraryPlaybackDecodesExplicitSourceAndStreamOriginWhileKeepingRC02FieldsOptional() throws {
        let legacy = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(
            #"{"status":"OK","source_path":"/generated/clip.mp4","relative_pts":0,"timebase_num":1,"timebase_den":1000}"#.utf8
        ))
        XCTAssertNil(legacy.source_pts)
        XCTAssertNil(legacy.stream_start_pts)

        let explicit = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(
            #"{"status":"OK","source_path":"/generated/clip.mp4","source_pts":1024,"stream_start_pts":1024,"relative_pts":0,"timebase_num":1,"timebase_den":1000}"#.utf8
        ))
        XCTAssertEqual(explicit.source_pts, 1024)
        XCTAssertEqual(explicit.stream_start_pts, 1024)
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

    @MainActor
    func testPlaybackControllerAwaitReadyToPlayReturnsFalseOnBoundedTimeout() async {
        let item = AVPlayerItem(url: URL(fileURLWithPath: "/nonexistent/vip-timeout-probe.mov"))
        let readiness = await PlaybackController.awaitReadiness(item, timeout: .milliseconds(30))
        XCTAssertEqual(readiness, .timedOut)

        let ready = await PlaybackController.awaitReadyToPlay(item, timeout: .milliseconds(30))
        XCTAssertFalse(ready)

        let immediateTimeout = await PlaybackController.awaitReadiness(item, timeout: .zero)
        XCTAssertEqual(immediateTimeout, .timedOut)
    }

    func testPlaybackControllerDiscoverValidationModePreservesRC02FallbackAndEnforcesRC03PresentationTime() {
        let rc02Mode = PlaybackController.discoverValidationMode(
            sourcePTS: nil,
            streamStartPTS: nil,
            relativePTS: 30,
            timebaseNumerator: 1,
            timebaseDenominator: 30
        )
        XCTAssertEqual(rc02Mode, .rc02SourceOffset(CMTime(value: 30, timescale: 30)))

        let rc03Mode = PlaybackController.discoverValidationMode(
            sourcePTS: 1054,
            streamStartPTS: 1024,
            relativePTS: 30,
            timebaseNumerator: 1,
            timebaseDenominator: 30
        )
        XCTAssertEqual(rc03Mode, .presentationTime(CMTime(value: 1054, timescale: 30)))

        // Mismatched source_pts - stream_start_pts != relative_pts fails closed.
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: 1055,
            streamStartPTS: 1024,
            relativePTS: 30,
            timebaseNumerator: 1,
            timebaseDenominator: 30
        ))

        // Partial RC03 fields (only one of source_pts / stream_start_pts present) fail closed.
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: 1054,
            streamStartPTS: nil,
            relativePTS: 30,
            timebaseNumerator: 1,
            timebaseDenominator: 30
        ))
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: nil,
            streamStartPTS: 1024,
            relativePTS: 30,
            timebaseNumerator: 1,
            timebaseDenominator: 30
        ))
    }

    @MainActor
    func testPlaybackControllerCoordinateSeekEnforcesEditListValidationAndReadinessModes() async {
        let url = URL(fileURLWithPath: "/synthetic/coordinator-probe.mov")
        let primingSegment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 1024, timescale: 12_288),
                                duration: CMTime(value: 61_440, timescale: 12_288)),
            target: CMTimeRange(start: .zero,
                                duration: CMTime(value: 61_440, timescale: 12_288))
        )
        let probePlayer = AVPlayer()
        var soughtTarget: CMTime?

        // Strict presentationTime succeeds on priming-offset edit list.
        let validCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [primingSegment] },
            makePlayer: { _ in probePlayer },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, target in
                soughtTarget = target
                return true
            }
        )
        let validOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(CMTime(value: 0, timescale: 12_288)),
            coordinator: validCoordinator
        )
        XCTAssertEqual(validOutcome, .completed(player: probePlayer, targetTime: CMTime(value: 0, timescale: 12_288)))
        XCTAssertEqual(CMTimeCompare(soughtTarget ?? .invalid, .zero), 0)

        // RC02 source offset maps contiguous source-domain segments accurately.
        let rc02Seg = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 10, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let rc02Coordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [rc02Seg] },
            makePlayer: { _ in probePlayer },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in true }
        )
        let rc02Outcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .rc02SourceOffset(CMTime(value: 30, timescale: 30)),
            coordinator: rc02Coordinator
        )
        XCTAssertEqual(rc02Outcome, .completed(player: probePlayer, targetTime: CMTime(value: 40, timescale: 30)))

        // Missing video track fails closed before creating player or seeking.
        var playerCreated = false
        var seekCalled = false
        let missingTrackCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in nil },
            makePlayer: { _ in
                playerCreated = true
                return AVPlayer()
            },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in
                seekCalled = true
                return true
            }
        )
        let missingTrackOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(.zero),
            coordinator: missingTrackCoordinator
        )
        XCTAssertEqual(missingTrackOutcome, .editListRejected(reason: .missingVideoTrack))
        XCTAssertFalse(playerCreated)
        XCTAssertFalse(seekCalled)

        // Segment load failure fails closed.
        let loadErrorCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in throw BridgeError.invalidPayload },
            makePlayer: { _ in
                playerCreated = true
                return AVPlayer()
            },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in
                seekCalled = true
                return true
            }
        )
        let loadErrorOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(.zero),
            coordinator: loadErrorCoordinator
        )
        XCTAssertEqual(loadErrorOutcome, .editListRejected(reason: .segmentLoadFailed))
        XCTAssertFalse(playerCreated)
        XCTAssertFalse(seekCalled)

        // Duration-warped edit list fails closed before creating player or seeking.
        let warpedSegment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 1000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 900, timescale: 1000))
        )
        let warpedCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [warpedSegment] },
            makePlayer: { _ in
                playerCreated = true
                return AVPlayer()
            },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in
                seekCalled = true
                return true
            }
        )
        let warpedOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(CMTime(value: 500, timescale: 1000)),
            coordinator: warpedCoordinator
        )
        XCTAssertEqual(warpedOutcome, .editListRejected(reason: .unmappedOrUnsupportedEditList))
        XCTAssertFalse(playerCreated)
        XCTAssertFalse(seekCalled)

        // Readiness timeout fails closed without seeking.
        let timeoutCoordinator = PlaybackSeekCoordinator(
            readinessTimeout: .milliseconds(25),
            loadVideoSegments: { _ in [primingSegment] },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .timedOut },
            performSeek: { _, _ in
                seekCalled = true
                return true
            }
        )
        let timeoutOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(.zero),
            coordinator: timeoutCoordinator
        )
        XCTAssertEqual(timeoutOutcome, .readinessFailed(timedOut: true))
        XCTAssertFalse(seekCalled)

        // Readiness failure fails closed without seeking.
        let readinessFailedCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [primingSegment] },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .failed },
            performSeek: { _, _ in
                seekCalled = true
                return true
            }
        )
        let readinessFailedOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(.zero),
            coordinator: readinessFailedCoordinator
        )
        XCTAssertEqual(readinessFailedOutcome, .readinessFailed(timedOut: false))
        XCTAssertFalse(seekCalled)

        // Failed zero-tolerance seek returns .seekFailed.
        let seekFailedCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [primingSegment] },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in false }
        )
        let seekFailedOutcome = await PlaybackController.coordinateSeek(
            url: url,
            mode: .presentationTime(.zero),
            coordinator: seekFailedCoordinator
        )
        XCTAssertEqual(seekFailedOutcome, .seekFailed)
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
