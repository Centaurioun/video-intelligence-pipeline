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

    func testPlaybackControllerPresentationMappingResultReportsEveryRefusalReason() {
        func segment(_ sourceStart: Int64, _ targetStart: Int64, _ duration: Int64,
                     targetDuration: Int64? = nil, isEmpty: Bool = false) -> PlaybackSegmentMapping {
            PlaybackSegmentMapping(
                isEmpty: isEmpty,
                source: CMTimeRange(start: CMTime(value: sourceStart, timescale: 1000),
                                    duration: CMTime(value: duration, timescale: 1000)),
                target: CMTimeRange(start: CMTime(value: targetStart, timescale: 1000),
                                    duration: CMTime(value: targetDuration ?? duration, timescale: 1000))
            )
        }

        let valid = segment(1000, 0, 1000)
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(CMTime(value: -1, timescale: 1000), segments: [valid]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(.invalid, segments: [valid]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(.indefinite, segments: [valid]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(CMTime(value: 500, timescale: 1000), segments: []),
            .failure(.emptySegments)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 1000, targetDuration: 0)]
            ),
            .failure(.invalidSegmentRange)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 0, targetDuration: 1000)]
            ),
            .failure(.invalidSegmentRange)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 1000, targetDuration: 900)]
            ),
            .failure(.durationMismatch)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 1000), segment(2000, 1100, 1000)]
            ),
            .failure(.timelineGapOrOverlap)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 1000), segment(2000, 900, 1000)]
            ),
            .failure(.timelineGapOrOverlap)
        )
        let leadingEmpty = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: .zero, duration: .zero),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 1000, timescale: 1000))
        )
        let trailingMedia = segment(0, 1000, 1000)
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 500, timescale: 1000), segments: [leadingEmpty, trailingMedia]
            ),
            .failure(.unmappedOrEmptyTarget)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(
                CMTime(value: 2500, timescale: 1000), segments: [leadingEmpty, trailingMedia]
            ),
            .failure(.unmappedOrEmptyTarget)
        )
        let mapped = PlaybackController.mapPresentationTimeToTargetResult(
            CMTime(value: 1500, timescale: 1000), segments: [leadingEmpty, trailingMedia]
        )
        XCTAssertEqual(mapped, .success(CMTime(value: 1500, timescale: 1000)))
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTarget(
                CMTime(value: 1500, timescale: 1000), segments: [leadingEmpty, trailingMedia]
            ),
            CMTime(value: 1500, timescale: 1000)
        )
    }

    func testPlaybackControllerSourceOffsetMappingResultReportsEveryRefusalReason() {
        let seg1 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 10, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let emptySeg = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 30, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 70, timescale: 30), duration: CMTime(value: 30, timescale: 30))
        )
        let invalidSeg = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: .zero),
            target: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 30, timescale: 30))
        )
        let warpedSeg = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 50, timescale: 30))
        )
        let gappedSeg = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 65, timescale: 30), duration: CMTime(value: 30, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 75, timescale: 30), duration: CMTime(value: 30, timescale: 30))
        )
        let overlappingSeg = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 55, timescale: 30), duration: CMTime(value: 30, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 65, timescale: 30), duration: CMTime(value: 30, timescale: 30))
        )
        let probe = CMTime(value: 30, timescale: 30)

        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(CMTime(value: -1, timescale: 30), segments: [seg1]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: []),
            .failure(.emptySegments)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1, emptySeg]),
            .failure(.unmappedOrEmptyTarget)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [invalidSeg]),
            .failure(.invalidSegmentRange)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [warpedSeg]),
            .failure(.durationMismatch)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1, gappedSeg]),
            .failure(.timelineGapOrOverlap)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1, overlappingSeg]),
            .failure(.timelineGapOrOverlap)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(CMTime(value: 90, timescale: 30), segments: [seg1]),
            .failure(.unmappedOrEmptyTarget)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1]),
            .success(CMTime(value: 40, timescale: 30))
        )
    }

    @MainActor
    func testPlaybackControllerSeekWhenReadyResultReportsMissingItemCancelledAndFailedItem() async {
        let emptyPlayer = AVPlayer()
        let missingResult = await PlaybackController.seekWhenReadyResult(player: emptyPlayer, to: .zero)
        guard case .failure(.missingPlayerItem) = missingResult else {
            return XCTFail("Expected .missingPlayerItem, got \(missingResult)")
        }
        let missingBool = await PlaybackController.seekWhenReady(player: emptyPlayer, to: .zero)
        XCTAssertFalse(missingBool)

        let preCancelledTask = Task { @MainActor in
            let player = AVPlayer()
            withUnsafeCurrentTask { $0?.cancel() }
            return await PlaybackController.seekWhenReadyResult(player: player, to: .zero)
        }
        let preCancelledResult = await preCancelledTask.value
        guard case .failure(.cancelled) = preCancelledResult else {
            return XCTFail("Expected .cancelled, got \(preCancelledResult)")
        }

        let failingPlayer = AVPlayer(playerItem: AVPlayerItem(url: URL(fileURLWithPath: "/nonexistent/vip-seek-fail.mov")))
        let failedResult = await PlaybackController.seekWhenReadyResult(player: failingPlayer, to: .zero)
        guard case .failure(.itemFailed) = failedResult else {
            return XCTFail("Expected .itemFailed, got \(failedResult)")
        }
    }
}
